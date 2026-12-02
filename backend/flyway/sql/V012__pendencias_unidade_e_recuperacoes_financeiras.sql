-- Pendências da unidade e recuperações financeiras por auditoria (Issue #56).

CREATE TABLE IF NOT EXISTS pendencias_unidade (
    id SERIAL PRIMARY KEY,
    filial_id INT NOT NULL,
    auditoria_origem_id INT NOT NULL,
    atividade_origem_id INT NULL,
    auditoria_solucao_id INT NULL,
    descricao TEXT NOT NULL,
    evolucao TEXT NULL,
    situacao VARCHAR(20) NOT NULL DEFAULT 'ABERTA',
    reincidente BOOLEAN NOT NULL DEFAULT FALSE,
    data_solucao DATE NULL,
    criado_por_id INT NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_pend_filial FOREIGN KEY (filial_id)
        REFERENCES filiais (id) ON DELETE RESTRICT,
    CONSTRAINT fk_pend_auditoria_origem FOREIGN KEY (auditoria_origem_id)
        REFERENCES auditorias (id) ON DELETE CASCADE,
    CONSTRAINT fk_pend_atividade_origem FOREIGN KEY (atividade_origem_id)
        REFERENCES atividades_auditoria (id) ON DELETE SET NULL,
    CONSTRAINT fk_pend_auditoria_solucao FOREIGN KEY (auditoria_solucao_id)
        REFERENCES auditorias (id) ON DELETE SET NULL,
    CONSTRAINT fk_pend_criado_por FOREIGN KEY (criado_por_id)
        REFERENCES usuarios (id) ON DELETE RESTRICT,
    CONSTRAINT ck_pend_situacao CHECK (
        situacao IN ('ABERTA', 'EM_ANDAMENTO', 'SOLUCIONADA', 'REINCIDENTE')
    )
);

CREATE INDEX IF NOT EXISTS ix_pend_filial_situacao
    ON pendencias_unidade (filial_id, situacao);

CREATE INDEX IF NOT EXISTS ix_pend_auditoria_origem
    ON pendencias_unidade (auditoria_origem_id);

CREATE TABLE IF NOT EXISTS recuperacoes_financeiras (
    id SERIAL PRIMARY KEY,
    filial_id INT NOT NULL,
    auditoria_id INT NOT NULL,
    atividade_id INT NULL,
    valor NUMERIC(14, 2) NOT NULL,
    data_recuperacao DATE NOT NULL,
    descricao TEXT NOT NULL,
    registrado_por_id INT NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_rec_filial FOREIGN KEY (filial_id)
        REFERENCES filiais (id) ON DELETE RESTRICT,
    CONSTRAINT fk_rec_auditoria FOREIGN KEY (auditoria_id)
        REFERENCES auditorias (id) ON DELETE CASCADE,
    CONSTRAINT fk_rec_atividade FOREIGN KEY (atividade_id)
        REFERENCES atividades_auditoria (id) ON DELETE SET NULL,
    CONSTRAINT fk_rec_registrado_por FOREIGN KEY (registrado_por_id)
        REFERENCES usuarios (id) ON DELETE RESTRICT,
    CONSTRAINT ck_rec_valor_positivo CHECK (valor > 0)
);

CREATE INDEX IF NOT EXISTS ix_rec_auditoria_id
    ON recuperacoes_financeiras (auditoria_id);

CREATE INDEX IF NOT EXISTS ix_rec_filial_data
    ON recuperacoes_financeiras (filial_id, data_recuperacao DESC);
