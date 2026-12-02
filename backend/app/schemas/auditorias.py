from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.domain.enums import SituacaoAnotacaoRevisao, SituacaoAtividade, StatusAuditoria
from app.domain.metricas.plano_acao import exige_plano_acao
from app.models.entities import AtividadeAnotacaoRevisao, Auditoria
from app.schemas.common import OrmOutputSchema, StrictInputSchema

MAX_TEXTO_LONGO = 10_000


def _validar_periodo(inicio: date | None, fim: date | None) -> None:
    if inicio is not None and fim is not None and fim < inicio:
        raise ValueError("O fim do período não pode ser anterior ao início.")


class AuditoriaCreateRequest(StrictInputSchema):
    categoria_id: int = Field(..., gt=0)
    filial_id: int = Field(..., gt=0)
    data_inicio: date
    data_prevista_termino: date | None = None
    catalogo_somente_auditoria_ids: list[int] = Field(default_factory=list)
    catalogo_perpetuar_unidade_ids: list[int] = Field(default_factory=list)
    realizado_por_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validar_datas_abertura(self) -> "AuditoriaCreateRequest":
        if self.data_prevista_termino is not None and self.data_prevista_termino < self.data_inicio:
            raise ValueError("A data prevista de término não pode ser anterior ao início.")
        return self


class AuditoriaUpdateRequest(StrictInputSchema):
    data_inicio: date | None = None
    data_final: date | None = None
    texto_introdutorio: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO)
    sugestoes_orientacoes: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO)
    equipe_participante_ids: list[int] | None = None

    @field_validator("equipe_participante_ids")
    @classmethod
    def validar_equipe_participante_ids(cls, valor: list[int] | None) -> list[int] | None:
        if valor is None:
            return None
        if any(uid <= 0 for uid in valor):
            raise ValueError("Todos os IDs de colaboradores da equipe devem ser maiores que zero.")
        if len(set(valor)) != len(valor):
            raise ValueError("A lista de colaboradores da equipe não pode conter IDs duplicados.")
        return valor


class AprovarAuditoriaRequest(StrictInputSchema):
    justificativa_override: str | None = Field(default=None, max_length=2_000)


class RejeitarAuditoriaRequest(StrictInputSchema):
    notas_revisao: str = Field(..., min_length=1, max_length=MAX_TEXTO_LONGO)


class PlanoAcaoUpdateRequest(StrictInputSchema):
    descricao_acoes: str = Field(..., min_length=1, max_length=MAX_TEXTO_LONGO)
    prazo_alvo: date
    responsavel: str = Field(..., min_length=1, max_length=200)


class PlanoAcaoOutput(BaseModel):
    exigido: bool
    descricao_acoes: str | None = None
    prazo_alvo: date | None = None
    responsavel: str | None = None


class ConcluirAuditoriaRequest(StrictInputSchema):
    contexto_apresentacao: str = Field(..., min_length=1, max_length=MAX_TEXTO_LONGO)
    forcar_conclusao: bool = False
    justificativa_forcada: str | None = Field(default=None, max_length=2_000)


class AtividadeCatalogoIncluirRequest(StrictInputSchema):
    catalogo_atividade_id: int = Field(..., gt=0)
    perpetuar_na_unidade: bool = False


class AtividadeCreateRequest(StrictInputSchema):
    atividade_desc: str = Field(..., min_length=3, max_length=300)
    testes_realizados: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO)
    observacao_resumo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO)
    nao_conformidade: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO)
    recomendacao: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO)
    situacao: SituacaoAtividade = SituacaoAtividade.PENDENTE
    periodo_inicio: date | None = None
    periodo_fim: date | None = None
    periodo_abrangido: str | None = Field(default=None, max_length=160)
    horas_gastas: Decimal | None = Field(
        default=None,
        ge=Decimal("0"),
        max_digits=6,
        decimal_places=2,
    )
    extensao_exames: str | None = Field(default=None, max_length=200)
    criterio_amostragem: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO)

    @model_validator(mode="after")
    def validar_periodo(self) -> "AtividadeCreateRequest":
        _validar_periodo(self.periodo_inicio, self.periodo_fim)
        return self


class AtividadeUpdateRequest(StrictInputSchema):
    atividade_desc: str | None = Field(default=None, min_length=3, max_length=300)
    testes_realizados: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO)
    observacao_resumo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO)
    nao_conformidade: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO)
    recomendacao: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO)
    situacao: SituacaoAtividade | None = None
    nao_realizada_nesta_visita: bool | None = None
    periodo_inicio: date | None = None
    periodo_fim: date | None = None
    periodo_abrangido: str | None = Field(default=None, max_length=160)
    horas_gastas: Decimal | None = Field(
        default=None,
        ge=Decimal("0"),
        max_digits=6,
        decimal_places=2,
    )
    extensao_exames: str | None = Field(default=None, max_length=200)
    criterio_amostragem: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO)

    @field_validator("situacao")
    @classmethod
    def situacao_nao_nula(cls, valor: SituacaoAtividade | None) -> SituacaoAtividade | None:
        return valor


class ItemComparativoVisitaOutput(BaseModel):
    catalogo_uuid: UUID
    tipo: str
    reincidencia: bool
    situacao_anterior: SituacaoAtividade | None = None
    situacao_atual: SituacaoAtividade | None = None
    nao_realizada_nesta_visita: bool


class ComparativoVisitaOutput(BaseModel):
    auditoria_id: int
    filial_id: int
    auditoria_anterior_id: int | None = None
    auditoria_anterior_codigo: str | None = None
    itens: list[ItemComparativoVisitaOutput]


class ColaboradorEquipeOutput(OrmOutputSchema):
    id: int
    codigo: str
    nome_completo: str
    cargo_funcional: str | None


class VisitaAnteriorAtividadeOutput(BaseModel):
    auditoria_id: int
    codigo_relatorio: str
    data_inicio: date
    status: StatusAuditoria
    atividade_id: int
    situacao: SituacaoAtividade
    nao_realizada_nesta_visita: bool
    periodo_abrangido: str | None = None
    horas_gastas: Decimal | None = None
    testes_realizados: str | None = None
    observacao_resumo: str | None = None
    nao_conformidade: str | None = None
    recomendacao: str | None = None


class HistoricoVisitasAtividadeOutput(BaseModel):
    atividade_id: int
    catalogo_atividade_uuid: UUID | None
    visitas: list[VisitaAnteriorAtividadeOutput]


class AtividadeOutput(OrmOutputSchema):
    id: int
    auditoria_id: int
    pop_origem_id: int | None
    catalogo_atividade_id: int | None
    catalogo_atividade_uuid: UUID | None
    peso_catalogo: Decimal | None
    nao_realizada_nesta_visita: bool
    realizado_por_id: int | None
    atividade_desc: str
    testes_realizados: str | None
    observacao_resumo: str | None
    nao_conformidade: str | None
    recomendacao: str | None
    situacao: SituacaoAtividade
    periodo_inicio: date | None
    periodo_fim: date | None
    periodo_abrangido: str | None
    horas_gastas: Decimal | None
    extensao_exames: str | None
    criterio_amostragem: str | None
    anotacoes_abertas_count: int = 0
    anotacoes_nao_lidas_count: int = 0
    criado_em: datetime
    atualizado_em: datetime


class AnotacaoRevisaoCreateRequest(StrictInputSchema):
    obs_revisor: str = Field(..., min_length=5, max_length=MAX_TEXTO_LONGO)

    @field_validator("obs_revisor")
    @classmethod
    def validar_obs_revisor(cls, valor: str) -> str:
        limpo = valor.strip()
        if len(limpo) < 5:
            raise ValueError("A observação do revisor deve ter pelo menos 5 caracteres.")
        return limpo


class AnotacaoRevisaoResponderRequest(StrictInputSchema):
    obs_auditor: str = Field(..., min_length=2, max_length=MAX_TEXTO_LONGO)

    @field_validator("obs_auditor")
    @classmethod
    def validar_obs_auditor(cls, valor: str) -> str:
        limpo = valor.strip()
        if len(limpo) < 2:
            raise ValueError("A resposta do auditor deve ter pelo menos 2 caracteres.")
        return limpo


class AnotacaoRevisaoOutput(OrmOutputSchema):
    id: int
    atividade_id: int
    revisor_id: int
    revisor_nome: str
    obs_revisor: str
    obs_auditor: str | None
    respondido_por_id: int | None
    respondido_por_nome: str | None
    respondido_em: datetime | None
    situacao: SituacaoAnotacaoRevisao
    lido_por_id: int | None
    lido_por_nome: str | None
    lido_em: datetime | None
    criado_em: datetime
    atualizado_em: datetime


class AnexoOutput(OrmOutputSchema):
    id: int
    auditoria_id: int
    enviado_por_id: int
    nome_original: str
    content_type: str
    tamanho_bytes: int
    criado_em: datetime


class AuditoriaResumoOutput(BaseModel):
    id: int
    codigo_relatorio: str
    ano_exercicio: int
    numero_sequencial: int
    data_inicio: date
    data_final: date | None
    status: StatusAuditoria
    categoria_id: int
    categoria_nome: str
    filial_id: int
    filial_nome: str
    realizado_por_id: int
    realizado_por_nome: str
    aprovado_por_id: int | None
    criado_em: datetime
    atualizado_em: datetime
    concluido_em: datetime | None
    nota_final: Decimal | None = None


class AuditoriaDetalheOutput(AuditoriaResumoOutput):
    notas_revisao: str | None
    contexto_apresentacao: str | None
    texto_introdutorio: str | None = None
    sugestoes_orientacoes: str | None = None
    equipe_participante: list[ColaboradorEquipeOutput] = Field(default_factory=list)
    nota_calculo_detalhe: dict[str, Any] | None = None
    plano_acao: PlanoAcaoOutput
    atividades: list[AtividadeOutput]
    anexos: list[AnexoOutput]


class DashboardResumoOutput(BaseModel):
    total: int
    em_elaboracao: int
    pendente_revisao: int
    aprovado: int
    concluido: int
    pendencias_abertas: int = 0
    total_recuperado: Decimal = Decimal("0.00")


def montar_resumo(auditoria: Auditoria) -> AuditoriaResumoOutput:
    return AuditoriaResumoOutput(
        id=auditoria.id,
        codigo_relatorio=auditoria.codigo_relatorio,
        ano_exercicio=auditoria.ano_exercicio,
        numero_sequencial=auditoria.numero_sequencial,
        data_inicio=auditoria.data_inicio,
        data_final=auditoria.data_final,
        status=auditoria.status,
        categoria_id=auditoria.categoria_id,
        categoria_nome=auditoria.categoria.nome,
        filial_id=auditoria.filial_id,
        filial_nome=auditoria.filial.nome,
        realizado_por_id=auditoria.realizado_por_id,
        realizado_por_nome=auditoria.realizado_por.nome_completo,
        aprovado_por_id=auditoria.aprovado_por_id,
        criado_em=auditoria.criado_em,
        atualizado_em=auditoria.atualizado_em,
        concluido_em=auditoria.concluido_em,
        nota_final=auditoria.nota_final,
    )


def montar_plano_acao(auditoria: Auditoria) -> PlanoAcaoOutput:
    situacoes = [atividade.situacao for atividade in auditoria.atividades]
    return PlanoAcaoOutput(
        exigido=exige_plano_acao(situacoes),
        descricao_acoes=auditoria.plano_descricao_acoes,
        prazo_alvo=auditoria.plano_prazo_alvo,
        responsavel=auditoria.plano_responsavel,
    )


def montar_anotacao_output(anot: AtividadeAnotacaoRevisao) -> AnotacaoRevisaoOutput:
    return AnotacaoRevisaoOutput(
        id=anot.id,
        atividade_id=anot.atividade_id,
        revisor_id=anot.revisor_id,
        revisor_nome=anot.revisor.nome_completo,
        obs_revisor=anot.obs_revisor,
        obs_auditor=anot.obs_auditor,
        respondido_por_id=anot.respondido_por_id,
        respondido_por_nome=(
            anot.respondido_por.nome_completo if anot.respondido_por is not None else None
        ),
        respondido_em=anot.respondido_em,
        situacao=anot.situacao,
        lido_por_id=anot.lido_por_id,
        lido_por_nome=anot.lido_por.nome_completo if anot.lido_por is not None else None,
        lido_em=anot.lido_em,
        criado_em=anot.criado_em,
        atualizado_em=anot.atualizado_em,
    )


def montar_detalhe(auditoria: Auditoria) -> AuditoriaDetalheOutput:
    resumo = montar_resumo(auditoria)
    return AuditoriaDetalheOutput(
        **resumo.model_dump(),
        notas_revisao=auditoria.notas_revisao,
        contexto_apresentacao=auditoria.contexto_apresentacao,
        texto_introdutorio=auditoria.texto_introdutorio,
        sugestoes_orientacoes=auditoria.sugestoes_orientacoes,
        equipe_participante=[
            ColaboradorEquipeOutput.model_validate(vinculo.usuario)
            for vinculo in auditoria.vinculos_equipe
        ],
        nota_calculo_detalhe=auditoria.nota_calculo_detalhe,
        plano_acao=montar_plano_acao(auditoria),
        atividades=[AtividadeOutput.model_validate(a) for a in auditoria.atividades],
        anexos=[AnexoOutput.model_validate(a) for a in auditoria.anexos],
    )
