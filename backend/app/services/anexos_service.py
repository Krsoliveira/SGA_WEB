import logging
import zipfile
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import (
    DadosInvalidosError,
    PayloadMuitoGrandeError,
    RecursoNaoEncontradoError,
)
from app.domain.policies import exigir_auditoria_em_elaboracao
from app.models.entities import AnexoAuditoria, Usuario
from app.repositories.auditorias_repo import buscar_anexo
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.services.auditorias_service import carregar_auditoria_resumo_no_alcance

logger = logging.getLogger("sga.anexos")

TAMANHO_CHUNK_BYTES = 64 * 1024
TAMANHO_MAXIMO_NOME_ORIGINAL = 255
CARACTERES_PROIBIDOS_NO_NOME = frozenset('<>:"|?*')

CONTENT_TYPE_POR_EXTENSAO: dict[str, str] = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
ENTRADA_OBRIGATORIA_OOXML: dict[str, str] = {
    ".xlsx": "xl/workbook.xml",
    ".docx": "word/document.xml",
}
ASSINATURA_PNG = b"\x89PNG\r\n\x1a\n"


def sanear_nome_original(nome: str | None) -> str:
    """Mantém apenas o nome-base, sem diretórios, controles ou caracteres de caminho."""
    base = Path((nome or "").replace("\\", "/")).name
    limpo = "".join(
        ch for ch in base if ch.isprintable() and ch not in CARACTERES_PROIBIDOS_NO_NOME
    )
    limpo = limpo.strip(" .")[:TAMANHO_MAXIMO_NOME_ORIGINAL]
    if not limpo:
        raise DadosInvalidosError("Nome de arquivo inválido.")
    return limpo


def _assinatura_confere(caminho: Path, extensao: str) -> bool:
    with caminho.open("rb") as arquivo:
        cabecalho = arquivo.read(16)

    if extensao == ".pdf":
        return cabecalho.startswith(b"%PDF-")
    if extensao == ".png":
        return cabecalho.startswith(ASSINATURA_PNG)
    if extensao in (".jpg", ".jpeg"):
        return cabecalho.startswith(b"\xff\xd8\xff")
    if extensao == ".webp":
        return cabecalho[:4] == b"RIFF" and cabecalho[8:12] == b"WEBP"

    entrada = ENTRADA_OBRIGATORIA_OOXML[extensao]
    try:
        with zipfile.ZipFile(caminho) as pacote:
            return entrada in pacote.namelist()
    except zipfile.BadZipFile:
        return False


def _gravar_em_stream(upload: UploadFile, destino: Path, limite_bytes: int) -> int:
    """Copia o corpo contando bytes durante a leitura; não depende de Content-Length."""
    total = 0
    with destino.open("xb") as saida:
        while chunk := upload.file.read(TAMANHO_CHUNK_BYTES):
            total += len(chunk)
            if total > limite_bytes:
                raise PayloadMuitoGrandeError(
                    f"O arquivo excede o limite permitido de {limite_bytes} bytes."
                )
            saida.write(chunk)
    return total


def _resolver_caminho_seguro(upload_dir: Path, nome_armazenado: str) -> Path:
    raiz = upload_dir.resolve()
    caminho = (raiz / nome_armazenado).resolve()
    if caminho.parent != raiz:
        raise RecursoNaoEncontradoError("Arquivo não encontrado.")
    return caminho


def salvar_anexo(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    upload: UploadFile,
    settings: Settings,
) -> AnexoAuditoria:
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    exigir_auditoria_em_elaboracao(auditoria.status)

    nome_original = sanear_nome_original(upload.filename)
    extensao = Path(nome_original).suffix.lower()
    if extensao not in CONTENT_TYPE_POR_EXTENSAO:
        permitidas = ", ".join(sorted(CONTENT_TYPE_POR_EXTENSAO))
        raise DadosInvalidosError(f"Tipo de arquivo não permitido. Use: {permitidas}.")

    pasta = settings.upload_dir
    pasta.mkdir(parents=True, exist_ok=True)
    nome_armazenado = f"{uuid4().hex}{extensao}"
    destino = _resolver_caminho_seguro(pasta, nome_armazenado)

    try:
        tamanho = _gravar_em_stream(upload, destino, settings.upload_max_bytes)
        if tamanho == 0:
            raise DadosInvalidosError("O arquivo enviado está vazio.")
        if not _assinatura_confere(destino, extensao):
            raise DadosInvalidosError("O conteúdo do arquivo não corresponde à extensão informada.")

        anexo = AnexoAuditoria(
            auditoria_id=auditoria.id,
            enviado_por_id=ator.id,
            nome_original=nome_original,
            nome_armazenado=nome_armazenado,
            content_type=CONTENT_TYPE_POR_EXTENSAO[extensao],
            tamanho_bytes=tamanho,
        )
        session.add(anexo)
        session.flush()
        registrar_trilha_auditoria(
            session,
            entidade="Auditoria",
            entidade_id=auditoria.id,
            acao="ANEXAR_EVIDENCIA",
            ator_id=ator.id,
            detalhes={"anexo_id": anexo.id, "tamanho_bytes": tamanho},
        )
        session.commit()
    except Exception:
        session.rollback()
        destino.unlink(missing_ok=True)
        raise
    return anexo


def obter_anexo_para_download(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    anexo_id: int,
    settings: Settings,
) -> tuple[AnexoAuditoria, Path]:
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    anexo = buscar_anexo(session, anexo_id)
    if anexo is None or anexo.auditoria_id != auditoria.id:
        raise RecursoNaoEncontradoError("Anexo não encontrado neste relatório.")

    caminho = _resolver_caminho_seguro(settings.upload_dir, anexo.nome_armazenado)
    if not caminho.is_file():
        logger.error("Arquivo físico ausente para o anexo %s", anexo.id)
        raise RecursoNaoEncontradoError("Arquivo não encontrado.")
    return anexo, caminho


def remover_anexo(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    anexo_id: int,
    settings: Settings,
) -> None:
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    exigir_auditoria_em_elaboracao(auditoria.status)
    anexo = buscar_anexo(session, anexo_id)
    if anexo is None or anexo.auditoria_id != auditoria.id:
        raise RecursoNaoEncontradoError("Anexo não encontrado neste relatório.")

    caminho = _resolver_caminho_seguro(settings.upload_dir, anexo.nome_armazenado)
    anexo_id_removido = anexo.id
    session.delete(anexo)
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="REMOVER_EVIDENCIA",
        ator_id=ator.id,
        detalhes={"anexo_id": anexo_id_removido},
    )
    session.commit()
    caminho.unlink(missing_ok=True)
