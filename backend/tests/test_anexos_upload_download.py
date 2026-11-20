import re
import zipfile
from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import PROBLEM_JSON_MEDIA_TYPE
from app.domain.enums import Role
from tests.helpers import (
    abrir_auditoria,
    criar_categoria,
    criar_filial,
    criar_usuario,
    headers_de,
)

PDF_VALIDO = b"%PDF-1.4\n% evidencia sintetica\n%%EOF\n"
NOME_FISICO_SEGURO = re.compile(r"^[0-9a-f]{32}\.[a-z]+$")


def _zip_com(entrada: str) -> bytes:
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as pacote:
        pacote.writestr(entrada, "<conteudo/>")
    return buffer.getvalue()


def _arquivos(pasta: Path) -> list[Path]:
    return sorted(pasta.glob("*")) if pasta.exists() else []


def test_upload_valida_extensao_assinatura_tamanho_e_nome_seguro(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor = criar_usuario(db_session, codigo="AUD-F1", username="aud.f1", role=Role.AUDITOR)
    categoria = criar_categoria(db_session, "Caixa")
    filial = criar_filial(db_session, "Matriz")
    headers = headers_de(auditor, test_settings)
    auditoria = abrir_auditoria(api_client, headers, categoria=categoria, filial=filial)
    url = f"/api/v1/auditorias/{auditoria['id']}/anexos"
    pasta = test_settings.upload_dir

    def enviar(nome: str, conteudo: bytes) -> int:
        resposta = api_client.post(
            url, headers=headers, files={"arquivo": (nome, conteudo, "application/octet-stream")}
        )
        return int(resposta.status_code)

    # Formatos aceitos têm assinatura coerente com a extensão.
    aceitos = {
        "laudo.pdf": PDF_VALIDO,
        "foto.png": b"\x89PNG\r\n\x1a\n" + b"0" * 32,
        "foto.JPG": b"\xff\xd8\xff\xe0" + b"0" * 32,
        "foto.webp": b"RIFF\x00\x00\x00\x00WEBP" + b"0" * 32,
        "planilha.xlsx": _zip_com("xl/workbook.xml"),
        "ata.docx": _zip_com("word/document.xml"),
    }
    for nome, conteudo in aceitos.items():
        assert enviar(nome, conteudo) == 201, nome
    assert len(_arquivos(pasta)) == len(aceitos)

    # Recusas: nada fica em disco.
    antes = _arquivos(pasta)
    assert enviar("malware.pdf", b"MZ\x90\x00" + b"0" * 64) == 400
    assert enviar("falsa.xlsx", _zip_com("outro/arquivo.xml")) == 400
    assert enviar("quebrada.docx", b"nao e zip") == 400
    assert enviar("script.exe", PDF_VALIDO) == 400
    assert enviar("sem_extensao", PDF_VALIDO) == 400
    assert enviar("vazio.pdf", b"") == 400
    assert _arquivos(pasta) == antes

    # O limite é contado na leitura, sem depender de Content-Length.
    test_settings.upload_max_bytes = 2048
    grande = api_client.post(
        url,
        headers=headers,
        files={"arquivo": ("grande.pdf", b"%PDF-" + b"0" * 3000, "application/pdf")},
    )
    assert grande.status_code == 413
    assert grande.headers["content-type"].startswith(PROBLEM_JSON_MEDIA_TYPE)
    assert _arquivos(pasta) == antes

    # Nome com travessia de diretório vira apenas o nome-base; o físico é um UUID.
    traversal = api_client.post(
        url,
        headers=headers,
        files={"arquivo": ("../../etc/passwd.pdf", PDF_VALIDO, "application/pdf")},
    )
    assert traversal.status_code == 201
    assert traversal.json()["nome_original"] == "passwd.pdf"
    for arquivo in _arquivos(pasta):
        assert arquivo.parent == pasta.resolve()
        assert NOME_FISICO_SEGURO.match(arquivo.name)


def test_download_remocao_alcance_e_bloqueio_fora_de_elaboracao(
    api_client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    auditor_a = criar_usuario(db_session, codigo="AUD-G1", username="aud.g1", role=Role.AUDITOR)
    auditor_b = criar_usuario(db_session, codigo="AUD-G2", username="aud.g2", role=Role.AUDITOR)
    categoria = criar_categoria(db_session, "Caixa")
    filial = criar_filial(db_session, "Matriz")
    h_a = headers_de(auditor_a, test_settings)
    h_b = headers_de(auditor_b, test_settings)
    auditoria = abrir_auditoria(api_client, h_a, categoria=categoria, filial=filial)
    outra = abrir_auditoria(api_client, h_a, categoria=categoria, filial=filial)
    base = f"/api/v1/auditorias/{auditoria['id']}"
    arquivos = {"arquivo": ("laudo.pdf", PDF_VALIDO, "application/pdf")}

    anexo = api_client.post(f"{base}/anexos", headers=h_a, files=arquivos).json()
    url_download = f"{base}/anexos/{anexo['id']}/download"

    baixado = api_client.get(url_download, headers=h_a)
    assert baixado.status_code == 200
    assert baixado.content == PDF_VALIDO
    assert baixado.headers["content-type"] == "application/pdf"
    assert baixado.headers["content-disposition"].startswith("attachment")
    assert baixado.headers["x-content-type-options"] == "nosniff"

    # Anti-IDOR: outro auditor não envia, baixa nem remove; anexo não migra entre relatórios.
    assert api_client.get(url_download, headers=h_b).status_code == 403
    assert api_client.post(f"{base}/anexos", headers=h_b, files=arquivos).status_code == 403
    assert api_client.delete(f"{base}/anexos/{anexo['id']}", headers=h_b).status_code == 403
    assert api_client.get(url_download).status_code == 401
    erro_cruzado = api_client.get(
        f"/api/v1/auditorias/{outra['id']}/anexos/{anexo['id']}/download", headers=h_a
    )
    assert erro_cruzado.status_code == 404
    assert api_client.get(f"{base}/anexos/99999/download", headers=h_a).status_code == 404

    # Arquivo físico ausente não derruba a API nem vaza caminho.
    fisico = next(test_settings.upload_dir.glob("*.pdf"))
    conteudo = fisico.read_bytes()
    fisico.unlink()
    sumido = api_client.get(url_download, headers=h_a)
    assert sumido.status_code == 404
    assert str(test_settings.upload_dir) not in sumido.text
    fisico.write_bytes(conteudo)

    # Fora de EM_ELABORACAO não se envia nem se remove evidência.
    atividades_relatorio = auditoria["atividades"]
    assert isinstance(atividades_relatorio, list)
    padrao = atividades_relatorio[0]
    assert isinstance(padrao, dict)
    assert (
        api_client.patch(
            f"{base}/atividades/{padrao['id']}",
            headers=h_a,
            json={"situacao": "SEM_IRREGULARIDADES"},
        ).status_code
        == 200
    )
    atividade = api_client.post(
        f"{base}/atividades",
        headers=h_a,
        json={"atividade_desc": "Contagem", "situacao": "SEM_IRREGULARIDADES"},
    )
    assert atividade.status_code == 201
    assert api_client.post(f"{base}/submeter", headers=h_a).status_code == 200
    assert api_client.post(f"{base}/anexos", headers=h_a, files=arquivos).status_code == 409
    assert api_client.delete(f"{base}/anexos/{anexo['id']}", headers=h_a).status_code == 409
    assert fisico.exists()

    # Em elaboração, a remoção apaga o registro e o arquivo físico.
    removivel = api_client.post(f"{base}/anexos", headers=h_b, files=arquivos)
    assert removivel.status_code == 403
    nova = api_client.post(
        f"/api/v1/auditorias/{outra['id']}/anexos", headers=h_a, files=arquivos
    ).json()
    fisicos_antes = len(list(test_settings.upload_dir.glob("*")))
    apagado = api_client.delete(
        f"/api/v1/auditorias/{outra['id']}/anexos/{nova['id']}", headers=h_a
    )
    assert apagado.status_code == 204
    assert len(list(test_settings.upload_dir.glob("*"))) == fisicos_antes - 1
    assert (
        api_client.get(
            f"/api/v1/auditorias/{outra['id']}/anexos/{nova['id']}/download", headers=h_a
        ).status_code
        == 404
    )
