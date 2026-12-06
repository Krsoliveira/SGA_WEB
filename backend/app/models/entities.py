from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.uuid_catalogo import gerar_uuid_catalogo
from app.domain.enums import (
    Role,
    SituacaoAnotacaoRevisao,
    SituacaoAtividade,
    SituacaoCronograma,
    SituacaoPendencia,
    StatusAuditoria,
    StatusPOP,
    TipoBlocoPOP,
)
from app.models.base import Base, utc_now


class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint("token_version >= 0", name="ck_usuarios_token_version_nao_negativo"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    nome_completo: Mapped[str] = mapped_column(String(120), nullable=False)
    username: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    senha_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    token_version: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    role: Mapped[Role] = mapped_column(
        Enum(Role, native_enum=False, length=20),
        default=Role.AUDITOR,
        nullable=False,
    )
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    gerente_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    cargo_funcional: Mapped[str | None] = mapped_column(String(100), nullable=True)
    data_admissao: Mapped[date | None] = mapped_column(Date, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    gerente: Mapped["Usuario | None"] = relationship(
        "Usuario",
        remote_side="Usuario.id",
        back_populates="equipe",
    )
    equipe: Mapped[list["Usuario"]] = relationship("Usuario", back_populates="gerente")


class TipoNegocio(Base):
    __tablename__ = "tipos_negocio"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    nome: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    ativa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    filiais: Mapped[list["Filial"]] = relationship("Filial", back_populates="tipo_negocio")
    catalogo_atividades: Mapped[list["CatalogoAtividadePadrao"]] = relationship(
        "CatalogoAtividadePadrao",
        back_populates="tipo_negocio",
    )


class FilialCatalogoPadrao(Base):
    __tablename__ = "filial_catalogo_padrao"

    filial_id: Mapped[int] = mapped_column(
        ForeignKey("filiais.id", ondelete="CASCADE"),
        primary_key=True,
    )
    catalogo_atividade_id: Mapped[int] = mapped_column(
        ForeignKey("catalogo_atividades_padrao.id", ondelete="CASCADE"),
        primary_key=True,
    )
    obrigatoria: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class Filial(Base):
    __tablename__ = "filiais"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    nome: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    cidade: Mapped[str] = mapped_column(String(100), nullable=False)
    uf: Mapped[str | None] = mapped_column(String(2), nullable=True)
    gestor_nome: Mapped[str | None] = mapped_column(String(160), nullable=True)
    gestor_tratamento: Mapped[str | None] = mapped_column(String(20), nullable=True)
    centro_custo: Mapped[str | None] = mapped_column(String(60), nullable=True)
    tipo_negocio_id: Mapped[int] = mapped_column(
        ForeignKey("tipos_negocio.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    ativa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    tipo_negocio: Mapped["TipoNegocio"] = relationship("TipoNegocio", back_populates="filiais")
    auditorias: Mapped[list["Auditoria"]] = relationship("Auditoria", back_populates="filial")
    vinculos_catalogo: Mapped[list["FilialCatalogoPadrao"]] = relationship(
        "FilialCatalogoPadrao",
        order_by="FilialCatalogoPadrao.catalogo_atividade_id",
        cascade="all, delete-orphan",
    )

    @property
    def catalogo_padrao_ids(self) -> list[int]:
        return [vinculo.catalogo_atividade_id for vinculo in self.vinculos_catalogo]

    @property
    def catalogo_itens(self) -> list[dict[str, Any]]:
        return [
            {
                "catalogo_atividade_id": vinculo.catalogo_atividade_id,
                "obrigatoria": vinculo.obrigatoria,
            }
            for vinculo in self.vinculos_catalogo
        ]


class CatalogoAtividadePadrao(Base):
    """Item de catálogo reutilizável com UUID imutável para comparativo entre visitas."""

    __tablename__ = "catalogo_atividades_padrao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        unique=True,
        nullable=False,
        default=gerar_uuid_catalogo,
    )
    tipo_negocio_id: Mapped[int] = mapped_column(
        ForeignKey("tipos_negocio.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    titulo: Mapped[str] = mapped_column(String(300), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    versao: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    objetivo: Mapped[str | None] = mapped_column(Text, nullable=True)
    risco: Mapped[str | None] = mapped_column(Text, nullable=True)
    norma: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sistema: Mapped[str | None] = mapped_column(String(160), nullable=True)
    passo_a_passo: Mapped[str | None] = mapped_column(Text, nullable=True)
    teste_modelo: Mapped[str | None] = mapped_column(Text, nullable=True)
    extensao_modelo: Mapped[str | None] = mapped_column(Text, nullable=True)
    criterio_modelo: Mapped[str | None] = mapped_column(Text, nullable=True)
    observacao_modelo: Mapped[str | None] = mapped_column(Text, nullable=True)
    peso: Mapped[Decimal] = mapped_column(Numeric(6, 3), default=Decimal("1.0"), nullable=False)
    ativa: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    tipo_negocio: Mapped["TipoNegocio"] = relationship(
        "TipoNegocio",
        back_populates="catalogo_atividades",
    )
    historico_pesos: Mapped[list["CatalogoAtividadePesoHistorico"]] = relationship(
        "CatalogoAtividadePesoHistorico",
        back_populates="catalogo_atividade",
    )
    historico_versoes: Mapped[list["CatalogoAtividadeVersao"]] = relationship(
        "CatalogoAtividadeVersao",
        back_populates="catalogo_atividade",
        cascade="all, delete-orphan",
    )


class CatalogoAtividadeVersao(Base):
    """Snapshot imutável de versões anteriores de um item do catálogo (PTA)."""

    __tablename__ = "catalogo_atividade_versoes"
    __table_args__ = (
        UniqueConstraint("catalogo_atividade_id", "versao", name="uq_cat_versao_unica"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    catalogo_atividade_id: Mapped[int] = mapped_column(
        ForeignKey("catalogo_atividades_padrao.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    versao: Mapped[int] = mapped_column(Integer, nullable=False)
    titulo: Mapped[str] = mapped_column(String(300), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    objetivo: Mapped[str | None] = mapped_column(Text, nullable=True)
    risco: Mapped[str | None] = mapped_column(Text, nullable=True)
    norma: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sistema: Mapped[str | None] = mapped_column(String(160), nullable=True)
    passo_a_passo: Mapped[str | None] = mapped_column(Text, nullable=True)
    teste_modelo: Mapped[str | None] = mapped_column(Text, nullable=True)
    extensao_modelo: Mapped[str | None] = mapped_column(Text, nullable=True)
    criterio_modelo: Mapped[str | None] = mapped_column(Text, nullable=True)
    observacao_modelo: Mapped[str | None] = mapped_column(Text, nullable=True)
    alterado_por_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    alterado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    catalogo_atividade: Mapped["CatalogoAtividadePadrao"] = relationship(
        "CatalogoAtividadePadrao",
        back_populates="historico_versoes",
    )
    alterado_por: Mapped["Usuario"] = relationship("Usuario", foreign_keys=[alterado_por_id])


class CatalogoAtividadePesoHistorico(Base):
    __tablename__ = "catalogo_atividade_peso_historico"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    catalogo_atividade_id: Mapped[int] = mapped_column(
        ForeignKey("catalogo_atividades_padrao.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    peso_anterior: Mapped[Decimal] = mapped_column(Numeric(6, 3), nullable=False)
    peso_novo: Mapped[Decimal] = mapped_column(Numeric(6, 3), nullable=False)
    alterado_por_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    alterado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    catalogo_atividade: Mapped["CatalogoAtividadePadrao"] = relationship(
        "CatalogoAtividadePadrao",
        back_populates="historico_pesos",
    )
    alterado_por: Mapped["Usuario"] = relationship("Usuario", foreign_keys=[alterado_por_id])


class Categoria(Base):
    __tablename__ = "categorias"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    nome: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    ativa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    pops: Mapped[list["POP"]] = relationship("POP", back_populates="categoria")
    auditorias: Mapped[list["Auditoria"]] = relationship("Auditoria", back_populates="categoria")


class SequenciaRelatorioAnual(Base):
    """Controla a numeração anual imutável (ex.: 2026.0001) por exercício UTC."""

    __tablename__ = "sequencias_relatorio_anual"

    ano: Mapped[int] = mapped_column(Integer, primary_key=True)
    ultimo_numero: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class POP(Base):
    __tablename__ = "pops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[StatusPOP] = mapped_column(
        Enum(StatusPOP, native_enum=False, length=30),
        default=StatusPOP.RASCUNHO,
        index=True,
        nullable=False,
    )
    categoria_id: Mapped[int] = mapped_column(
        ForeignKey("categorias.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    autor_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    categoria: Mapped["Categoria"] = relationship("Categoria", back_populates="pops")
    autor: Mapped["Usuario"] = relationship("Usuario", foreign_keys=[autor_id])
    passos: Mapped[list["PassoPOP"]] = relationship(
        "PassoPOP",
        back_populates="pop",
        cascade="all, delete-orphan",
        order_by="PassoPOP.ordem",
    )


class PassoPOP(Base):
    __tablename__ = "passos_pop"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pop_id: Mapped[int] = mapped_column(
        ForeignKey("pops.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    tipo: Mapped[TipoBlocoPOP] = mapped_column(
        Enum(TipoBlocoPOP, native_enum=False, length=30),
        default=TipoBlocoPOP.TEXTO,
        nullable=False,
    )
    conteudo: Mapped[str] = mapped_column(Text, nullable=False)
    ordem: Mapped[int] = mapped_column(Integer, nullable=False)

    pop: Mapped["POP"] = relationship("POP", back_populates="passos")


class Auditoria(Base):
    __tablename__ = "auditorias"
    __table_args__ = (
        UniqueConstraint(
            "ano_exercicio",
            "numero_sequencial",
            name="uq_auditorias_exercicio_sequencial",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo_relatorio: Mapped[str] = mapped_column(
        String(20), unique=True, index=True, nullable=False
    )
    ano_exercicio: Mapped[int] = mapped_column(Integer, nullable=False)
    numero_sequencial: Mapped[int] = mapped_column(Integer, nullable=False)
    data_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    data_final: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[StatusAuditoria] = mapped_column(
        Enum(StatusAuditoria, native_enum=False, length=30),
        default=StatusAuditoria.EM_ELABORACAO,
        index=True,
        nullable=False,
    )
    notas_revisao: Mapped[str | None] = mapped_column(Text, nullable=True)
    contexto_apresentacao: Mapped[str | None] = mapped_column(Text, nullable=True)
    texto_introdutorio: Mapped[str | None] = mapped_column(Text, nullable=True)
    sugestoes_orientacoes: Mapped[str | None] = mapped_column(Text, nullable=True)
    plano_descricao_acoes: Mapped[str | None] = mapped_column(Text, nullable=True)
    plano_prazo_alvo: Mapped[date | None] = mapped_column(Date, nullable=True)
    plano_responsavel: Mapped[str | None] = mapped_column(String(200), nullable=True)
    nota_final: Mapped[Decimal | None] = mapped_column(Numeric(4, 1), nullable=True)
    nota_calculo_detalhe: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    categoria_id: Mapped[int] = mapped_column(
        ForeignKey("categorias.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    filial_id: Mapped[int] = mapped_column(
        ForeignKey("filiais.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    realizado_por_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    aprovado_por_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
    concluido_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    categoria: Mapped["Categoria"] = relationship("Categoria", back_populates="auditorias")
    filial: Mapped["Filial"] = relationship("Filial", back_populates="auditorias")
    realizado_por: Mapped["Usuario"] = relationship("Usuario", foreign_keys=[realizado_por_id])
    aprovado_por: Mapped["Usuario | None"] = relationship("Usuario", foreign_keys=[aprovado_por_id])
    atividades: Mapped[list["AtividadeAuditoria"]] = relationship(
        "AtividadeAuditoria",
        back_populates="auditoria",
        cascade="all, delete-orphan",
        order_by="AtividadeAuditoria.id",
    )
    anexos: Mapped[list["AnexoAuditoria"]] = relationship(
        "AnexoAuditoria",
        back_populates="auditoria",
        cascade="all, delete-orphan",
        order_by="AnexoAuditoria.id",
    )
    vinculos_equipe: Mapped[list["AuditoriaColaborador"]] = relationship(
        "AuditoriaColaborador",
        cascade="all, delete-orphan",
        order_by="AuditoriaColaborador.usuario_id",
    )


class AuditoriaColaborador(Base):
    __tablename__ = "auditoria_colaboradores"

    auditoria_id: Mapped[int] = mapped_column(
        ForeignKey("auditorias.id", ondelete="CASCADE"),
        primary_key=True,
    )
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        primary_key=True,
        index=True,
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    usuario: Mapped["Usuario"] = relationship("Usuario")


class AtividadeAuditoria(Base):
    __tablename__ = "atividades_auditoria"
    __table_args__ = (
        CheckConstraint(
            "horas_gastas IS NULL OR horas_gastas >= 0",
            name="ck_atividade_horas_gastas_nao_negativas",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    auditoria_id: Mapped[int] = mapped_column(
        ForeignKey("auditorias.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    pop_origem_id: Mapped[int | None] = mapped_column(
        ForeignKey("pops.id", ondelete="SET NULL"),
        nullable=True,
    )
    catalogo_atividade_id: Mapped[int | None] = mapped_column(
        ForeignKey("catalogo_atividades_padrao.id", ondelete="SET NULL"),
        nullable=True,
    )
    catalogo_atividade_uuid: Mapped[UUID | None] = mapped_column(nullable=True, index=True)
    peso_catalogo: Mapped[Decimal | None] = mapped_column(Numeric(6, 3), nullable=True)
    nao_realizada_nesta_visita: Mapped[bool] = mapped_column(
        default=False,
        nullable=False,
    )
    realizado_por_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
    )
    atividade_desc: Mapped[str] = mapped_column(String(300), nullable=False)
    testes_realizados: Mapped[str | None] = mapped_column(Text, nullable=True)
    observacao_resumo: Mapped[str | None] = mapped_column(Text, nullable=True)
    nao_conformidade: Mapped[str | None] = mapped_column(Text, nullable=True)
    recomendacao: Mapped[str | None] = mapped_column(Text, nullable=True)
    situacao: Mapped[SituacaoAtividade] = mapped_column(
        Enum(SituacaoAtividade, native_enum=False, length=40),
        default=SituacaoAtividade.PENDENTE,
        nullable=False,
    )
    periodo_inicio: Mapped[date | None] = mapped_column(Date, nullable=True)
    periodo_fim: Mapped[date | None] = mapped_column(Date, nullable=True)
    periodo_abrangido: Mapped[str | None] = mapped_column(String(160), nullable=True)
    horas_gastas: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    extensao_exames: Mapped[str | None] = mapped_column(String(200), nullable=True)
    criterio_amostragem: Mapped[str | None] = mapped_column(Text, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    auditoria: Mapped["Auditoria"] = relationship("Auditoria", back_populates="atividades")
    realizado_por: Mapped["Usuario | None"] = relationship(
        "Usuario", foreign_keys=[realizado_por_id]
    )
    anotacoes_revisao: Mapped[list["AtividadeAnotacaoRevisao"]] = relationship(
        "AtividadeAnotacaoRevisao",
        back_populates="atividade",
        cascade="all, delete-orphan",
        order_by="AtividadeAnotacaoRevisao.criado_em.desc()",
    )

    @property
    def anotacoes_abertas_count(self) -> int:
        return sum(
            1 for anot in self.anotacoes_revisao if anot.situacao != SituacaoAnotacaoRevisao.SANADA
        )

    @property
    def anotacoes_nao_lidas_count(self) -> int:
        return sum(1 for anot in self.anotacoes_revisao if anot.lido_em is None)


class AtividadeAnotacaoRevisao(Base):
    """Anotação de revisão item a item vinculada a uma atividade da auditoria."""

    __tablename__ = "atividade_anotacoes_revisao"
    __table_args__ = (
        CheckConstraint(
            "situacao IN ('ABERTA', 'RESPONDIDA', 'SANADA')",
            name="ck_anot_rev_situacao",
        ),
        Index("ix_anot_rev_atividade_criado", "atividade_id", "criado_em"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    atividade_id: Mapped[int] = mapped_column(
        ForeignKey("atividades_auditoria.id", ondelete="CASCADE"),
        nullable=False,
    )
    revisor_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    obs_revisor: Mapped[str] = mapped_column(Text, nullable=False)
    obs_auditor: Mapped[str | None] = mapped_column(Text, nullable=True)
    respondido_por_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
    )
    respondido_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    situacao: Mapped[SituacaoAnotacaoRevisao] = mapped_column(
        Enum(SituacaoAnotacaoRevisao, native_enum=False, length=20),
        default=SituacaoAnotacaoRevisao.ABERTA,
        nullable=False,
    )
    lido_por_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
    )
    lido_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    atividade: Mapped["AtividadeAuditoria"] = relationship(
        "AtividadeAuditoria",
        back_populates="anotacoes_revisao",
    )
    revisor: Mapped["Usuario"] = relationship("Usuario", foreign_keys=[revisor_id])
    respondido_por: Mapped["Usuario | None"] = relationship(
        "Usuario", foreign_keys=[respondido_por_id]
    )
    lido_por: Mapped["Usuario | None"] = relationship("Usuario", foreign_keys=[lido_por_id])


class AnexoAuditoria(Base):
    __tablename__ = "anexos_auditoria"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    auditoria_id: Mapped[int] = mapped_column(
        ForeignKey("auditorias.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    enviado_por_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    nome_original: Mapped[str] = mapped_column(String(255), nullable=False)
    nome_armazenado: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    content_type: Mapped[str] = mapped_column(String(120), nullable=False)
    tamanho_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    auditoria: Mapped["Auditoria"] = relationship("Auditoria", back_populates="anexos")
    enviado_por: Mapped["Usuario"] = relationship("Usuario", foreign_keys=[enviado_por_id])


class TrilhaAuditoria(Base):
    """Registro append-only de transições críticas e ações administrativas."""

    __tablename__ = "trilhas_auditoria"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entidade: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    entidade_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    acao: Mapped[str] = mapped_column(String(60), nullable=False)
    ator_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
    )
    detalhes: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class PendenciaUnidade(Base):
    """Pendência operacional vinculada a uma filial e originada em uma auditoria."""

    __tablename__ = "pendencias_unidade"
    __table_args__ = (
        CheckConstraint(
            "situacao IN ('ABERTA', 'EM_ANDAMENTO', 'SOLUCIONADA', 'REINCIDENTE')",
            name="ck_pend_situacao",
        ),
        Index("ix_pend_filial_situacao", "filial_id", "situacao"),
        Index("ix_pend_auditoria_origem", "auditoria_origem_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filial_id: Mapped[int] = mapped_column(
        ForeignKey("filiais.id", ondelete="RESTRICT"),
        nullable=False,
    )
    auditoria_origem_id: Mapped[int] = mapped_column(
        ForeignKey("auditorias.id", ondelete="CASCADE"),
        nullable=False,
    )
    atividade_origem_id: Mapped[int | None] = mapped_column(
        ForeignKey("atividades_auditoria.id", ondelete="SET NULL"),
        nullable=True,
    )
    auditoria_solucao_id: Mapped[int | None] = mapped_column(
        ForeignKey("auditorias.id", ondelete="SET NULL"),
        nullable=True,
    )
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    evolucao: Mapped[str | None] = mapped_column(Text, nullable=True)
    situacao: Mapped[SituacaoPendencia] = mapped_column(
        Enum(SituacaoPendencia, native_enum=False, length=20),
        default=SituacaoPendencia.ABERTA,
        nullable=False,
    )
    reincidente: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    data_solucao: Mapped[date | None] = mapped_column(Date, nullable=True)
    criado_por_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    filial: Mapped["Filial"] = relationship("Filial", foreign_keys=[filial_id])
    auditoria_origem: Mapped["Auditoria"] = relationship(
        "Auditoria", foreign_keys=[auditoria_origem_id]
    )
    auditoria_solucao: Mapped["Auditoria | None"] = relationship(
        "Auditoria", foreign_keys=[auditoria_solucao_id]
    )
    criado_por: Mapped["Usuario"] = relationship("Usuario", foreign_keys=[criado_por_id])


class RecuperacaoFinanceira(Base):
    """Registro de valor financeiro recuperado durante ou em decorrência de uma auditoria."""

    __tablename__ = "recuperacoes_financeiras"
    __table_args__ = (
        CheckConstraint("valor > 0", name="ck_rec_valor_positivo"),
        Index("ix_rec_auditoria_id", "auditoria_id"),
        Index("ix_rec_filial_data", "filial_id", "data_recuperacao"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filial_id: Mapped[int] = mapped_column(
        ForeignKey("filiais.id", ondelete="RESTRICT"),
        nullable=False,
    )
    auditoria_id: Mapped[int] = mapped_column(
        ForeignKey("auditorias.id", ondelete="CASCADE"),
        nullable=False,
    )
    atividade_id: Mapped[int | None] = mapped_column(
        ForeignKey("atividades_auditoria.id", ondelete="SET NULL"),
        nullable=True,
    )
    valor: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    data_recuperacao: Mapped[date] = mapped_column(Date, nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    registrado_por_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    filial: Mapped["Filial"] = relationship("Filial", foreign_keys=[filial_id])
    auditoria: Mapped["Auditoria"] = relationship("Auditoria", foreign_keys=[auditoria_id])
    registrado_por: Mapped["Usuario"] = relationship("Usuario", foreign_keys=[registrado_por_id])


class PlanejamentoAnualUnidade(Base):
    """Meta anual de auditorias planejadas por filial e trimestre."""

    __tablename__ = "planejamento_anual_unidade"
    __table_args__ = (
        UniqueConstraint("ano", "filial_id", name="uq_plan_ano_filial"),
        CheckConstraint("ano BETWEEN 2020 AND 2100", name="ck_plan_ano"),
        CheckConstraint("t1_planejado >= 0", name="ck_plan_t1_nao_negativo"),
        CheckConstraint("t2_planejado >= 0", name="ck_plan_t2_nao_negativo"),
        CheckConstraint("t3_planejado >= 0", name="ck_plan_t3_nao_negativo"),
        CheckConstraint("t4_planejado >= 0", name="ck_plan_t4_nao_negativo"),
        Index("ix_plan_ano", "ano"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ano: Mapped[int] = mapped_column(Integer, nullable=False)
    filial_id: Mapped[int] = mapped_column(
        ForeignKey("filiais.id", ondelete="RESTRICT"),
        nullable=False,
    )
    t1_planejado: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    t2_planejado: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    t3_planejado: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    t4_planejado: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    observacao: Mapped[str | None] = mapped_column(Text, nullable=True)
    atualizado_por_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    filial: Mapped["Filial"] = relationship("Filial", foreign_keys=[filial_id])
    atualizado_por: Mapped["Usuario"] = relationship("Usuario", foreign_keys=[atualizado_por_id])


class CronogramaVisita(Base):
    """Agendamento e acompanhamento de visitas de auditoria no cronograma."""

    __tablename__ = "cronograma_visitas"
    __table_args__ = (
        CheckConstraint("ano BETWEEN 2020 AND 2100", name="ck_cron_ano"),
        CheckConstraint("trimestre BETWEEN 1 AND 4", name="ck_cron_trimestre"),
        CheckConstraint(
            "situacao IN ('PLANEJADA', 'EM_EXECUCAO', 'REALIZADA', 'ADIADA', 'CANCELADA')",
            name="ck_cron_situacao",
        ),
        CheckConstraint(
            "data_fim_prevista >= data_inicio_prevista",
            name="ck_cron_datas_previstas",
        ),
        CheckConstraint("dias_uteis_previstos >= 1", name="ck_cron_dias_uteis_previstos"),
        CheckConstraint(
            "data_inicio_realizada IS NULL OR data_fim_realizada IS NULL "
            "OR data_fim_realizada >= data_inicio_realizada",
            name="ck_cron_datas_realizadas",
        ),
        CheckConstraint(
            "dias_uteis_realizados IS NULL OR dias_uteis_realizados >= 1",
            name="ck_cron_dias_uteis_realizados",
        ),
        Index("ix_cron_ano_trimestre", "ano", "trimestre"),
        Index("ix_cron_filial_ano", "filial_id", "ano"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ano: Mapped[int] = mapped_column(Integer, nullable=False)
    trimestre: Mapped[int] = mapped_column(Integer, nullable=False)
    filial_id: Mapped[int] = mapped_column(
        ForeignKey("filiais.id", ondelete="RESTRICT"),
        nullable=False,
    )
    auditor_lider_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
    )
    auditoria_id: Mapped[int | None] = mapped_column(
        ForeignKey("auditorias.id", ondelete="SET NULL"),
        nullable=True,
    )
    data_inicio_prevista: Mapped[date] = mapped_column(Date, nullable=False)
    data_fim_prevista: Mapped[date] = mapped_column(Date, nullable=False)
    dias_uteis_previstos: Mapped[int] = mapped_column(Integer, nullable=False)
    data_inicio_realizada: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_fim_realizada: Mapped[date | None] = mapped_column(Date, nullable=True)
    dias_uteis_realizados: Mapped[int | None] = mapped_column(Integer, nullable=True)
    situacao: Mapped[SituacaoCronograma] = mapped_column(
        Enum(SituacaoCronograma, native_enum=False, length=20),
        default=SituacaoCronograma.PLANEJADA,
        nullable=False,
    )
    observacao: Mapped[str | None] = mapped_column(Text, nullable=True)
    criado_por_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    filial: Mapped["Filial"] = relationship("Filial", foreign_keys=[filial_id])
    auditor_lider: Mapped["Usuario | None"] = relationship(
        "Usuario", foreign_keys=[auditor_lider_id]
    )
    auditoria: Mapped["Auditoria | None"] = relationship("Auditoria", foreign_keys=[auditoria_id])
    criado_por: Mapped["Usuario"] = relationship("Usuario", foreign_keys=[criado_por_id])
