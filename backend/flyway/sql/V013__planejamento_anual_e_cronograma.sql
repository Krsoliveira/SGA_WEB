-- Planejamento anual por unidade e cronograma de visitas de auditoria (Issue #58).

CREATE TABLE IF NOT EXISTS planejamento_anual_unidade (
    id SERIAL PRIMARY KEY,
    ano INT NOT NULL,
    filial_id INT NOT NULL,
    t1_planejado INT NOT NULL DEFAULT 0,
    t2_planejado INT NOT NULL DEFAULT 0,
    t3_planejado INT NOT NULL DEFAULT 0,
    t4_planejado INT NOT NULL DEFAULT 0,
    observacao TEXT NULL,
    atualizado_por_id INT NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_plan_filial FOREIGN KEY (filial_id)
        REFERENCES filiais (id) ON DELETE RESTRICT,
    CONSTRAINT fk_plan_atualizado_por FOREIGN KEY (atualizado_por_id)
        REFERENCES usuarios (id) ON DELETE RESTRICT,
    CONSTRAINT uq_plan_ano_filial UNIQUE (ano, filial_id),
    CONSTRAINT ck_plan_ano CHECK (ano BETWEEN 2020 AND 2100),
    CONSTRAINT ck_plan_t1_nao_negativo CHECK (t1_planejado >= 0),
    CONSTRAINT ck_plan_t2_nao_negativo CHECK (t2_planejado >= 0),
    CONSTRAINT ck_plan_t3_nao_negativo CHECK (t3_planejado >= 0),
    CONSTRAINT ck_plan_t4_nao_negativo CHECK (t4_planejado >= 0)
);

CREATE INDEX IF NOT EXISTS ix_plan_ano
    ON planejamento_anual_unidade (ano);

CREATE TABLE IF NOT EXISTS cronograma_visitas (
    id SERIAL PRIMARY KEY,
    ano INT NOT NULL,
    trimestre INT NOT NULL,
    filial_id INT NOT NULL,
    auditor_lider_id INT NULL,
    auditoria_id INT NULL,
    data_inicio_prevista DATE NOT NULL,
    data_fim_prevista DATE NOT NULL,
    dias_uteis_previstos INT NOT NULL,
    data_inicio_realizada DATE NULL,
    data_fim_realizada DATE NULL,
    dias_uteis_realizados INT NULL,
    situacao VARCHAR(20) NOT NULL DEFAULT 'PLANEJADA',
    observacao TEXT NULL,
    criado_por_id INT NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_cron_filial FOREIGN KEY (filial_id)
        REFERENCES filiais (id) ON DELETE RESTRICT,
    CONSTRAINT fk_cron_auditor_lider FOREIGN KEY (auditor_lider_id)
        REFERENCES usuarios (id) ON DELETE SET NULL,
    CONSTRAINT fk_cron_auditoria FOREIGN KEY (auditoria_id)
        REFERENCES auditorias (id) ON DELETE SET NULL,
    CONSTRAINT fk_cron_criado_por FOREIGN KEY (criado_por_id)
        REFERENCES usuarios (id) ON DELETE RESTRICT,
    CONSTRAINT ck_cron_ano CHECK (ano BETWEEN 2020 AND 2100),
    CONSTRAINT ck_cron_trimestre CHECK (trimestre BETWEEN 1 AND 4),
    CONSTRAINT ck_cron_situacao CHECK (
        situacao IN ('PLANEJADA', 'EM_EXECUCAO', 'REALIZADA', 'ADIADA', 'CANCELADA')
    ),
    CONSTRAINT ck_cron_datas_previstas CHECK (data_fim_prevista >= data_inicio_prevista),
    CONSTRAINT ck_cron_dias_uteis_previstos CHECK (dias_uteis_previstos >= 1),
    CONSTRAINT ck_cron_datas_realizadas CHECK (
        data_inicio_realizada IS NULL
        OR data_fim_realizada IS NULL
        OR data_fim_realizada >= data_inicio_realizada
    ),
    CONSTRAINT ck_cron_dias_uteis_realizados CHECK (
        dias_uteis_realizados IS NULL OR dias_uteis_realizados >= 1
    )
);

CREATE INDEX IF NOT EXISTS ix_cron_ano_trimestre
    ON cronograma_visitas (ano, trimestre);

CREATE INDEX IF NOT EXISTS ix_cron_filial_ano
    ON cronograma_visitas (filial_id, ano);
