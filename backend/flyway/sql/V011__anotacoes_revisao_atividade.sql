-- Anotações de revisão item a item por atividade de auditoria (Issue #54).

CREATE TABLE IF NOT EXISTS atividade_anotacoes_revisao (
    id SERIAL PRIMARY KEY,
    atividade_id INT NOT NULL,
    revisor_id INT NOT NULL,
    obs_revisor TEXT NOT NULL,
    obs_auditor TEXT NULL,
    respondido_por_id INT NULL,
    respondido_em TIMESTAMPTZ NULL,
    situacao VARCHAR(20) NOT NULL DEFAULT 'ABERTA',
    lido_por_id INT NULL,
    lido_em TIMESTAMPTZ NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_anot_rev_atividade FOREIGN KEY (atividade_id)
        REFERENCES atividades_auditoria (id) ON DELETE CASCADE,
    CONSTRAINT fk_anot_rev_revisor FOREIGN KEY (revisor_id)
        REFERENCES usuarios (id) ON DELETE RESTRICT,
    CONSTRAINT fk_anot_rev_respondido_por FOREIGN KEY (respondido_por_id)
        REFERENCES usuarios (id) ON DELETE SET NULL,
    CONSTRAINT fk_anot_rev_lido_por FOREIGN KEY (lido_por_id)
        REFERENCES usuarios (id) ON DELETE SET NULL,
    CONSTRAINT ck_anot_rev_situacao CHECK (situacao IN ('ABERTA', 'RESPONDIDA', 'SANADA'))
);

CREATE INDEX IF NOT EXISTS ix_anot_rev_atividade_criado
    ON atividade_anotacoes_revisao (atividade_id, criado_em DESC);
