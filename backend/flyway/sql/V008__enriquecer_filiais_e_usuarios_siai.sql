-- Enriquecimento de unidades (filiais), pacote obrigatório e dados funcionais (SIAI).

ALTER TABLE filiais
    ADD COLUMN IF NOT EXISTS uf CHAR(2) NULL,
    ADD COLUMN IF NOT EXISTS gestor_nome VARCHAR(160) NULL,
    ADD COLUMN IF NOT EXISTS gestor_tratamento VARCHAR(20) NULL,
    ADD COLUMN IF NOT EXISTS centro_custo VARCHAR(60) NULL;

ALTER TABLE filiais
    ADD CONSTRAINT ck_filiais_uf_maiuscula
        CHECK (uf IS NULL OR uf ~ '^[A-Z]{2}$');

ALTER TABLE filial_catalogo_padrao
    ADD COLUMN IF NOT EXISTS obrigatoria BOOLEAN NOT NULL DEFAULT TRUE;

ALTER TABLE usuarios
    ADD COLUMN IF NOT EXISTS cargo_funcional VARCHAR(100) NULL,
    ADD COLUMN IF NOT EXISTS data_admissao DATE NULL;
