from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateTable

from app.core.config import get_settings
from app.core.database import get_db, get_engine, get_session_factory
from app.core.errors import AcessoNegadoError, ConflitoDeEstadoError, RegraDeNegocioError
from app.domain.enums import Role, SituacaoAtividade, StatusAuditoria
from app.domain.policies import (
    exigir_alcance_sobre_auditoria,
    exigir_auditoria_em_elaboracao,
    validar_campos_situacao_atividade,
    validar_transicao_aprovacao,
    validar_transicao_conclusao,
    validar_transicao_rejeicao,
    validar_transicao_submissao,
)
from app.models import Base, Filial
from app.repositories.query_utils import (
    LIKE_ESCAPE_CHAR,
    MAX_PAGE_SIZE,
    padrao_contem_like,
    paginar_consulta,
)

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def build_alembic_config() -> Config:
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    cfg.attributes["configure_logger"] = False
    return cfg


def test_alembic_upgrade_downgrade_e_fidelidade_ao_metadata(tmp_path: Path) -> None:
    db_path = tmp_path / "alembic_roundtrip.sqlite3"
    engine = create_engine(f"sqlite:///{db_path}")

    with engine.begin() as conn:
        cfg = build_alembic_config()
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")

    tabelas_apos_upgrade = set(inspect(engine).get_table_names())
    esperadas = {
        "alembic_version",
        "usuarios",
        "filiais",
        "categorias",
        "sequencias_relatorio_anual",
        "pops",
        "passos_pop",
        "auditorias",
        "atividades_auditoria",
        "anexos_auditoria",
        "trilhas_auditoria",
    }
    assert esperadas.issubset(tabelas_apos_upgrade)

    with engine.connect() as conn:
        mc = MigrationContext.configure(conn)
        diffs = compare_metadata(mc, Base.metadata)
        assert diffs == []

    with engine.begin() as conn:
        cfg = build_alembic_config()
        cfg.attributes["connection"] = conn
        command.downgrade(cfg, "base")

    tabelas_apos_downgrade = set(inspect(engine).get_table_names()) - {"alembic_version"}
    assert tabelas_apos_downgrade == set()

    with engine.begin() as conn:
        cfg = build_alembic_config()
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")

    engine.dispose()


def test_ddl_postgresql_compila_com_timestamptz_para_todas_as_tabelas() -> None:
    dialect = create_engine("postgresql+psycopg://sga:sga@localhost:5432/sga").dialect
    ddls = [
        str(CreateTable(table).compile(dialect=dialect)) for table in Base.metadata.tables.values()
    ]
    sql_completo = "\n".join(ddls)

    assert "TIMESTAMP WITH TIME ZONE" in sql_completo
    assert "uq_auditorias_exercicio_sequencial" in sql_completo


def test_busca_like_escapa_curingas_e_paginacao_aplica_teto() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        session.add_all(
            [
                Filial(nome="Unidade Matriz", cidade="Curitiba"),
                Filial(nome="Filial_Sul", cidade="Joinville"),
                Filial(nome="Filial 100% Digital", cidade="São Paulo"),
            ]
        )
        session.commit()

        # Busca por "%" literal só encontra quem realmente contém "%" no texto
        stmt_percent = select(Filial).where(
            Filial.nome.ilike(padrao_contem_like("%"), escape=LIKE_ESCAPE_CHAR)
        )
        res_percent = paginar_consulta(session, stmt_percent, page=1, size=500)
        assert res_percent.size == MAX_PAGE_SIZE
        assert res_percent.total == 1
        assert res_percent.items[0].nome == "Filial 100% Digital"

        # Busca por "Filial_S" com "_" escapado não casa com "Filial X"
        session.add(Filial(nome="FilialXSul", cidade="Londrina"))
        session.commit()
        stmt_underscore = select(Filial).where(
            Filial.nome.ilike(padrao_contem_like("Filial_Sul"), escape=LIKE_ESCAPE_CHAR)
        )
        res_underscore = paginar_consulta(session, stmt_underscore, page=1, size=10)
        assert res_underscore.total == 1
        assert res_underscore.items[0].nome == "Filial_Sul"

    engine.dispose()


def test_regras_de_alcance_segregacao_e_maquina_de_estados() -> None:
    # 1. Anti-IDOR: auditor não acessa relatório de outro auditor
    with pytest.raises(AcessoNegadoError):
        exigir_alcance_sobre_auditoria(
            usuario_id=10,
            usuario_role=Role.AUDITOR,
            equipe_ids=set(),
            realizado_por_id=20,
        )

    # 2. Bloqueio por estado fora de elaboração
    with pytest.raises(ConflitoDeEstadoError):
        exigir_auditoria_em_elaboracao(StatusAuditoria.APROVADO)

    # 3. Submissão recusa relatório sem atividades ou com atividade PENDENTE
    with pytest.raises(RegraDeNegocioError):
        validar_transicao_submissao(
            status_atual=StatusAuditoria.EM_ELABORACAO,
            usuario_id=10,
            usuario_role=Role.AUDITOR,
            equipe_ids=set(),
            realizado_por_id=10,
            situacoes_atividades=[],
        )

    with pytest.raises(RegraDeNegocioError):
        validar_transicao_submissao(
            status_atual=StatusAuditoria.EM_ELABORACAO,
            usuario_id=10,
            usuario_role=Role.AUDITOR,
            equipe_ids=set(),
            realizado_por_id=10,
            situacoes_atividades=[
                SituacaoAtividade.SEM_IRREGULARIDADES,
                SituacaoAtividade.PENDENTE,
            ],
        )

    # 4. Segregação de funções: Manager não aprova o próprio relatório
    with pytest.raises(AcessoNegadoError):
        validar_transicao_aprovacao(
            status_atual=StatusAuditoria.PENDENTE_REVISAO,
            revisor_id=5,
            revisor_role=Role.MANAGER,
            equipe_ids={10, 11},
            realizado_por_id=5,
        )

    # Manager aprova relatório de auditor da própria equipe
    override = validar_transicao_aprovacao(
        status_atual=StatusAuditoria.PENDENTE_REVISAO,
        revisor_id=5,
        revisor_role=Role.MANAGER,
        equipe_ids={10, 11},
        realizado_por_id=10,
    )
    assert override is False

    # Admin em autoaprovação exige justificativa explícita
    with pytest.raises(RegraDeNegocioError):
        validar_transicao_aprovacao(
            status_atual=StatusAuditoria.PENDENTE_REVISAO,
            revisor_id=1,
            revisor_role=Role.ADMIN,
            equipe_ids=set(),
            realizado_por_id=1,
            justificativa_override="curta",
        )

    override_admin = validar_transicao_aprovacao(
        status_atual=StatusAuditoria.PENDENTE_REVISAO,
        revisor_id=1,
        revisor_role=Role.ADMIN,
        equipe_ids=set(),
        realizado_por_id=1,
        justificativa_override="Aprovação emergencial sem outro gestor ativo na filial.",
    )
    assert override_admin is True


def test_regras_de_rejeicao_conclusao_e_situacao_atividade() -> None:
    # Rejeição exige justificativa mínima
    with pytest.raises(RegraDeNegocioError):
        validar_transicao_rejeicao(
            status_atual=StatusAuditoria.PENDENTE_REVISAO,
            revisor_id=5,
            revisor_role=Role.MANAGER,
            equipe_ids={10},
            realizado_por_id=10,
            notas_revisao="curto",
        )

    # Situação com irregularidade exige não conformidade e recomendação
    with pytest.raises(RegraDeNegocioError):
        validar_campos_situacao_atividade(
            situacao=SituacaoAtividade.IRREGULARIDADE_GRAVE,
            nao_conformidade="Divergência de estoque físico.",
            recomendacao="   ",
        )

    validar_campos_situacao_atividade(
        situacao=SituacaoAtividade.SEM_IRREGULARIDADES,
        nao_conformidade=None,
        recomendacao=None,
    )

    # Conclusão fora de APROVADO falha para Auditor/Manager e exige Admin + justificativa
    with pytest.raises(ConflitoDeEstadoError):
        validar_transicao_conclusao(
            status_atual=StatusAuditoria.EM_ELABORACAO,
            usuario_id=5,
            usuario_role=Role.MANAGER,
            equipe_ids={10},
            realizado_por_id=10,
            contexto_apresentacao="Reunião realizada.",
            forcar_conclusao=True,
            justificativa_forcada="Tentativa de bypass por gerente.",
        )

    forcada = validar_transicao_conclusao(
        status_atual=StatusAuditoria.EM_ELABORACAO,
        usuario_id=1,
        usuario_role=Role.ADMIN,
        equipe_ids=set(),
        realizado_por_id=10,
        contexto_apresentacao="Ata da reunião de encerramento.",
        forcar_conclusao=True,
        justificativa_forcada="Unidade encerrada; conclusão administrativa autorizada.",
    )
    assert forcada is True

    # Fluxo padrão de conclusão a partir de APROVADO
    assert (
        validar_transicao_conclusao(
            status_atual=StatusAuditoria.APROVADO,
            usuario_id=10,
            usuario_role=Role.AUDITOR,
            equipe_ids=set(),
            realizado_por_id=10,
            contexto_apresentacao="Apresentado à gerência regional.",
        )
        is False
    )

    # Recusas adicionais da máquina de estados: estados inválidos e campos obrigatórios
    with pytest.raises(ConflitoDeEstadoError):
        validar_transicao_submissao(
            status_atual=StatusAuditoria.APROVADO,
            usuario_id=10,
            usuario_role=Role.AUDITOR,
            equipe_ids=set(),
            realizado_por_id=10,
            situacoes_atividades=[SituacaoAtividade.SEM_IRREGULARIDADES],
        )

    with pytest.raises(ConflitoDeEstadoError):
        validar_transicao_aprovacao(
            status_atual=StatusAuditoria.EM_ELABORACAO,
            revisor_id=5,
            revisor_role=Role.MANAGER,
            equipe_ids={10},
            realizado_por_id=10,
        )

    with pytest.raises(AcessoNegadoError):
        validar_transicao_rejeicao(
            status_atual=StatusAuditoria.PENDENTE_REVISAO,
            revisor_id=10,
            revisor_role=Role.AUDITOR,
            equipe_ids=set(),
            realizado_por_id=10,
            notas_revisao="Tentativa de devolução pelo próprio auditor.",
        )

    with pytest.raises(ConflitoDeEstadoError):
        validar_transicao_rejeicao(
            status_atual=StatusAuditoria.APROVADO,
            revisor_id=5,
            revisor_role=Role.MANAGER,
            equipe_ids={10},
            realizado_por_id=10,
            notas_revisao="Tentativa de devolver relatório já aprovado.",
        )

    validar_transicao_rejeicao(
        status_atual=StatusAuditoria.PENDENTE_REVISAO,
        revisor_id=5,
        revisor_role=Role.MANAGER,
        equipe_ids={10},
        realizado_por_id=10,
        notas_revisao="Anexar comprovante assinado na atividade 2.",
    )

    with pytest.raises(ConflitoDeEstadoError):
        validar_transicao_conclusao(
            status_atual=StatusAuditoria.CONCLUIDO,
            usuario_id=1,
            usuario_role=Role.ADMIN,
            equipe_ids=set(),
            realizado_por_id=10,
            contexto_apresentacao="Nova tentativa em relatório arquivado.",
        )

    with pytest.raises(RegraDeNegocioError):
        validar_transicao_conclusao(
            status_atual=StatusAuditoria.APROVADO,
            usuario_id=10,
            usuario_role=Role.AUDITOR,
            equipe_ids=set(),
            realizado_por_id=10,
            contexto_apresentacao="   ",
        )

    with pytest.raises(RegraDeNegocioError):
        validar_transicao_conclusao(
            status_atual=StatusAuditoria.EM_ELABORACAO,
            usuario_id=1,
            usuario_role=Role.ADMIN,
            equipe_ids=set(),
            realizado_por_id=10,
            contexto_apresentacao="Ata registrada.",
            forcar_conclusao=True,
            justificativa_forcada="curta",
        )


def test_calculo_total_paginas_e_ciclo_de_sessao_get_db(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    db_file = tmp_path / "sessao_get_db.sqlite3"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("JWT_SECRET_KEY", "segredo_de_teste_unitario_com_mais_de_32_bytes_validos")
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()

    try:
        Base.metadata.create_all(get_engine())

        # Caminho de sucesso do gerador get_db() + cálculo de total_pages vazio e paginado
        gen_ok = get_db()
        sessao = next(gen_ok)
        vazio = paginar_consulta(sessao, select(Filial), page=1, size=2)
        assert vazio.total_pages == 0

        sessao.add_all(
            [
                Filial(nome="Filial A", cidade="Curitiba"),
                Filial(nome="Filial B", cidade="Joinville"),
                Filial(nome="Filial C", cidade="Florianópolis"),
            ]
        )
        sessao.commit()
        paginado = paginar_consulta(sessao, select(Filial).order_by(Filial.id), page=1, size=2)
        assert paginado.total == 3
        assert paginado.total_pages == 2
        with pytest.raises(StopIteration):
            next(gen_ok)

        # Em exceção não tratada, get_db() deve fazer rollback e descartar gravação pendente
        gen_erro = get_db()
        sessao_erro = next(gen_erro)
        sessao_erro.add(Filial(nome="Filial Abortada", cidade="Maringá"))
        sessao_erro.flush()
        with pytest.raises(RuntimeError, match="falha simulada"):
            gen_erro.throw(RuntimeError("falha simulada"))

        gen_check = get_db()
        sessao_check = next(gen_check)
        nomes = list(sessao_check.scalars(select(Filial.nome)).all())
        assert "Filial Abortada" not in nomes
        with pytest.raises(StopIteration):
            next(gen_check)
    finally:
        get_engine().dispose()
        get_session_factory.cache_clear()
        get_engine.cache_clear()
        get_settings.cache_clear()
