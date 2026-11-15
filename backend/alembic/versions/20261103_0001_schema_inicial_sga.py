"""Schema inicial do SGA para PostgreSQL 17.

Revision ID: 20261103_0001
Revises: None
Create Date: 2026-11-03 21:25:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261103_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "categorias",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("ativa", sa.Boolean(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_categorias")),
        sa.UniqueConstraint("nome", name=op.f("uq_categorias_nome")),
    )

    op.create_table(
        "filiais",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("cidade", sa.String(length=100), nullable=False),
        sa.Column("ativa", sa.Boolean(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_filiais")),
        sa.UniqueConstraint("nome", name=op.f("uq_filiais_nome")),
    )

    op.create_table(
        "sequencias_relatorio_anual",
        sa.Column("ano", sa.Integer(), nullable=False),
        sa.Column("ultimo_numero", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("ano", name=op.f("pk_sequencias_relatorio_anual")),
    )

    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("codigo", sa.String(length=50), nullable=False),
        sa.Column("nome_completo", sa.String(length=120), nullable=False),
        sa.Column("username", sa.String(length=60), nullable=False),
        sa.Column("senha_hash", sa.String(length=256), nullable=False),
        sa.Column(
            "role",
            sa.Enum("ADMIN", "MANAGER", "AUDITOR", name="role", native_enum=False, length=20),
            nullable=False,
        ),
        sa.Column("ativo", sa.Boolean(), nullable=False),
        sa.Column("gerente_id", sa.Integer(), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["gerente_id"],
            ["usuarios.id"],
            name=op.f("fk_usuarios_gerente_id_usuarios"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_usuarios")),
        sa.UniqueConstraint("username", name=op.f("uq_usuarios_username")),
    )
    op.create_index(op.f("ix_usuarios_codigo"), "usuarios", ["codigo"], unique=True)
    op.create_index(op.f("ix_usuarios_gerente_id"), "usuarios", ["gerente_id"], unique=False)

    op.create_table(
        "auditorias",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("codigo_relatorio", sa.String(length=20), nullable=False),
        sa.Column("ano_exercicio", sa.Integer(), nullable=False),
        sa.Column("numero_sequencial", sa.Integer(), nullable=False),
        sa.Column("data_inicio", sa.Date(), nullable=False),
        sa.Column("data_final", sa.Date(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "EM_ELABORACAO",
                "PENDENTE_REVISAO",
                "APROVADO",
                "CONCLUIDO",
                name="statusauditoria",
                native_enum=False,
                length=30,
            ),
            nullable=False,
        ),
        sa.Column("notas_revisao", sa.Text(), nullable=True),
        sa.Column("contexto_apresentacao", sa.Text(), nullable=True),
        sa.Column("categoria_id", sa.Integer(), nullable=False),
        sa.Column("filial_id", sa.Integer(), nullable=False),
        sa.Column("realizado_por_id", sa.Integer(), nullable=False),
        sa.Column("aprovado_por_id", sa.Integer(), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("concluido_em", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["aprovado_por_id"],
            ["usuarios.id"],
            name=op.f("fk_auditorias_aprovado_por_id_usuarios"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["categoria_id"],
            ["categorias.id"],
            name=op.f("fk_auditorias_categoria_id_categorias"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["filial_id"],
            ["filiais.id"],
            name=op.f("fk_auditorias_filial_id_filiais"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["realizado_por_id"],
            ["usuarios.id"],
            name=op.f("fk_auditorias_realizado_por_id_usuarios"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_auditorias")),
        sa.UniqueConstraint(
            "ano_exercicio",
            "numero_sequencial",
            name="uq_auditorias_exercicio_sequencial",
        ),
    )
    op.create_index(
        op.f("ix_auditorias_categoria_id"), "auditorias", ["categoria_id"], unique=False
    )
    op.create_index(
        op.f("ix_auditorias_codigo_relatorio"),
        "auditorias",
        ["codigo_relatorio"],
        unique=True,
    )
    op.create_index(op.f("ix_auditorias_filial_id"), "auditorias", ["filial_id"], unique=False)
    op.create_index(
        op.f("ix_auditorias_realizado_por_id"),
        "auditorias",
        ["realizado_por_id"],
        unique=False,
    )
    op.create_index(op.f("ix_auditorias_status"), "auditorias", ["status"], unique=False)

    op.create_table(
        "pops",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("titulo", sa.String(length=200), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "RASCUNHO",
                "PENDENTE_REVISAO",
                "PUBLICADO",
                "ARQUIVADO",
                name="statuspop",
                native_enum=False,
                length=30,
            ),
            nullable=False,
        ),
        sa.Column("categoria_id", sa.Integer(), nullable=False),
        sa.Column("autor_id", sa.Integer(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["autor_id"],
            ["usuarios.id"],
            name=op.f("fk_pops_autor_id_usuarios"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["categoria_id"],
            ["categorias.id"],
            name=op.f("fk_pops_categoria_id_categorias"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pops")),
    )
    op.create_index(op.f("ix_pops_categoria_id"), "pops", ["categoria_id"], unique=False)
    op.create_index(op.f("ix_pops_status"), "pops", ["status"], unique=False)

    op.create_table(
        "trilhas_auditoria",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("entidade", sa.String(length=50), nullable=False),
        sa.Column("entidade_id", sa.Integer(), nullable=False),
        sa.Column("acao", sa.String(length=60), nullable=False),
        sa.Column("ator_id", sa.Integer(), nullable=True),
        sa.Column("detalhes", sa.JSON(), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["ator_id"],
            ["usuarios.id"],
            name=op.f("fk_trilhas_auditoria_ator_id_usuarios"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trilhas_auditoria")),
    )
    op.create_index(
        op.f("ix_trilhas_auditoria_entidade"),
        "trilhas_auditoria",
        ["entidade"],
        unique=False,
    )
    op.create_index(
        op.f("ix_trilhas_auditoria_entidade_id"),
        "trilhas_auditoria",
        ["entidade_id"],
        unique=False,
    )

    op.create_table(
        "anexos_auditoria",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("auditoria_id", sa.Integer(), nullable=False),
        sa.Column("enviado_por_id", sa.Integer(), nullable=False),
        sa.Column("nome_original", sa.String(length=255), nullable=False),
        sa.Column("nome_armazenado", sa.String(length=100), nullable=False),
        sa.Column("content_type", sa.String(length=120), nullable=False),
        sa.Column("tamanho_bytes", sa.Integer(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["auditoria_id"],
            ["auditorias.id"],
            name=op.f("fk_anexos_auditoria_auditoria_id_auditorias"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["enviado_por_id"],
            ["usuarios.id"],
            name=op.f("fk_anexos_auditoria_enviado_por_id_usuarios"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_anexos_auditoria")),
        sa.UniqueConstraint("nome_armazenado", name=op.f("uq_anexos_auditoria_nome_armazenado")),
    )
    op.create_index(
        op.f("ix_anexos_auditoria_auditoria_id"),
        "anexos_auditoria",
        ["auditoria_id"],
        unique=False,
    )

    op.create_table(
        "atividades_auditoria",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("auditoria_id", sa.Integer(), nullable=False),
        sa.Column("pop_origem_id", sa.Integer(), nullable=True),
        sa.Column("realizado_por_id", sa.Integer(), nullable=True),
        sa.Column("atividade_desc", sa.String(length=300), nullable=False),
        sa.Column("testes_realizados", sa.Text(), nullable=True),
        sa.Column("observacao_resumo", sa.Text(), nullable=True),
        sa.Column("nao_conformidade", sa.Text(), nullable=True),
        sa.Column("recomendacao", sa.Text(), nullable=True),
        sa.Column(
            "situacao",
            sa.Enum(
                "PENDENTE",
                "SEM_IRREGULARIDADES",
                "SEM_IRREGULARIDADES_COM_RESSALVA",
                "IRREGULARIDADE_LEVE",
                "IRREGULARIDADE_GRAVE",
                "FRAUDE",
                name="situacaoatividade",
                native_enum=False,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column("periodo_inicio", sa.Date(), nullable=True),
        sa.Column("periodo_fim", sa.Date(), nullable=True),
        sa.Column("extensao_exames", sa.String(length=200), nullable=True),
        sa.Column("criterio_amostragem", sa.Text(), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["auditoria_id"],
            ["auditorias.id"],
            name=op.f("fk_atividades_auditoria_auditoria_id_auditorias"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["pop_origem_id"],
            ["pops.id"],
            name=op.f("fk_atividades_auditoria_pop_origem_id_pops"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["realizado_por_id"],
            ["usuarios.id"],
            name=op.f("fk_atividades_auditoria_realizado_por_id_usuarios"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_atividades_auditoria")),
    )
    op.create_index(
        op.f("ix_atividades_auditoria_auditoria_id"),
        "atividades_auditoria",
        ["auditoria_id"],
        unique=False,
    )

    op.create_table(
        "passos_pop",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("pop_id", sa.Integer(), nullable=False),
        sa.Column(
            "tipo",
            sa.Enum(
                "TEXTO",
                "ALERTA",
                "TITULO_SECAO",
                name="tipoblocopop",
                native_enum=False,
                length=30,
            ),
            nullable=False,
        ),
        sa.Column("conteudo", sa.Text(), nullable=False),
        sa.Column("ordem", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["pop_id"],
            ["pops.id"],
            name=op.f("fk_passos_pop_pop_id_pops"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_passos_pop")),
    )
    op.create_index(op.f("ix_passos_pop_pop_id"), "passos_pop", ["pop_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_passos_pop_pop_id"), table_name="passos_pop")
    op.drop_table("passos_pop")

    op.drop_index(op.f("ix_atividades_auditoria_auditoria_id"), table_name="atividades_auditoria")
    op.drop_table("atividades_auditoria")

    op.drop_index(op.f("ix_anexos_auditoria_auditoria_id"), table_name="anexos_auditoria")
    op.drop_table("anexos_auditoria")

    op.drop_index(op.f("ix_trilhas_auditoria_entidade_id"), table_name="trilhas_auditoria")
    op.drop_index(op.f("ix_trilhas_auditoria_entidade"), table_name="trilhas_auditoria")
    op.drop_table("trilhas_auditoria")

    op.drop_index(op.f("ix_pops_status"), table_name="pops")
    op.drop_index(op.f("ix_pops_categoria_id"), table_name="pops")
    op.drop_table("pops")

    op.drop_index(op.f("ix_auditorias_status"), table_name="auditorias")
    op.drop_index(op.f("ix_auditorias_realizado_por_id"), table_name="auditorias")
    op.drop_index(op.f("ix_auditorias_filial_id"), table_name="auditorias")
    op.drop_index(op.f("ix_auditorias_codigo_relatorio"), table_name="auditorias")
    op.drop_index(op.f("ix_auditorias_categoria_id"), table_name="auditorias")
    op.drop_table("auditorias")

    op.drop_index(op.f("ix_usuarios_gerente_id"), table_name="usuarios")
    op.drop_index(op.f("ix_usuarios_codigo"), table_name="usuarios")
    op.drop_table("usuarios")

    op.drop_table("sequencias_relatorio_anual")
    op.drop_table("filiais")
    op.drop_table("categorias")
