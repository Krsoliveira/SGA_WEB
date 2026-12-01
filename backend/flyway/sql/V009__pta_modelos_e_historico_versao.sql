-- Enriquecimento do Catálogo como PTA (Programa de Trabalho de Auditoria) versionado (SIAI).

ALTER TABLE catalogo_atividades_padrao
    ADD COLUMN IF NOT EXISTS versao INTEGER NOT NULL DEFAULT 1,
    ADD COLUMN IF NOT EXISTS objetivo TEXT NULL,
    ADD COLUMN IF NOT EXISTS risco TEXT NULL,
    ADD COLUMN IF NOT EXISTS norma VARCHAR(255) NULL,
    ADD COLUMN IF NOT EXISTS sistema VARCHAR(160) NULL,
    ADD COLUMN IF NOT EXISTS passo_a_passo TEXT NULL,
    ADD COLUMN IF NOT EXISTS teste_modelo TEXT NULL,
    ADD COLUMN IF NOT EXISTS extensao_modelo TEXT NULL,
    ADD COLUMN IF NOT EXISTS criterio_modelo TEXT NULL,
    ADD COLUMN IF NOT EXISTS observacao_modelo TEXT NULL;

ALTER TABLE catalogo_atividades_padrao
    ADD CONSTRAINT ck_catalogo_versao_positiva CHECK (versao >= 1);

CREATE TABLE IF NOT EXISTS catalogo_atividade_versoes (
    id SERIAL PRIMARY KEY,
    catalogo_atividade_id INTEGER NOT NULL,
    versao INTEGER NOT NULL,
    titulo VARCHAR(300) NOT NULL,
    descricao TEXT NULL,
    objetivo TEXT NULL,
    risco TEXT NULL,
    norma VARCHAR(255) NULL,
    sistema VARCHAR(160) NULL,
    passo_a_passo TEXT NULL,
    teste_modelo TEXT NULL,
    extensao_modelo TEXT NULL,
    criterio_modelo TEXT NULL,
    observacao_modelo TEXT NULL,
    alterado_por_id INTEGER NOT NULL,
    alterado_em TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_cat_versao_catalogo FOREIGN KEY (catalogo_atividade_id)
        REFERENCES catalogo_atividades_padrao (id) ON DELETE CASCADE,
    CONSTRAINT fk_cat_versao_usuario FOREIGN KEY (alterado_por_id)
        REFERENCES usuarios (id) ON DELETE RESTRICT,
    CONSTRAINT uq_cat_versao_unica UNIQUE (catalogo_atividade_id, versao)
);

CREATE INDEX IF NOT EXISTS ix_cat_versao_catalogo_versao
    ON catalogo_atividade_versoes (catalogo_atividade_id, versao DESC);
