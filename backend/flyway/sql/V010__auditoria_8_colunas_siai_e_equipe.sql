-- Execução de auditoria em 8 colunas SIAI, textos do relatório e equipe participante.

ALTER TABLE auditorias
    ADD COLUMN IF NOT EXISTS texto_introdutorio TEXT NULL,
    ADD COLUMN IF NOT EXISTS sugestoes_orientacoes TEXT NULL;

ALTER TABLE atividades_auditoria
    ADD COLUMN IF NOT EXISTS periodo_abrangido VARCHAR(160) NULL,
    ADD COLUMN IF NOT EXISTS horas_gastas NUMERIC(6, 2) NULL;

ALTER TABLE atividades_auditoria
    ADD CONSTRAINT ck_atividade_horas_gastas_nao_negativas
        CHECK (horas_gastas IS NULL OR horas_gastas >= 0);

CREATE TABLE IF NOT EXISTS auditoria_colaboradores (
    auditoria_id INTEGER NOT NULL,
    usuario_id INTEGER NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT pk_auditoria_colaboradores PRIMARY KEY (auditoria_id, usuario_id),
    CONSTRAINT fk_aud_colab_auditoria FOREIGN KEY (auditoria_id)
        REFERENCES auditorias (id) ON DELETE CASCADE,
    CONSTRAINT fk_aud_colab_usuario FOREIGN KEY (usuario_id)
        REFERENCES usuarios (id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS ix_aud_colab_usuario_id
    ON auditoria_colaboradores (usuario_id);
