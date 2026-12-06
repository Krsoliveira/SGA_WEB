-- V014: Contador monotônico de versão de credencial/papel para revogação determinística de JWT (ADR-0009)

ALTER TABLE usuarios
    ADD COLUMN IF NOT EXISTS token_version INTEGER NOT NULL DEFAULT 0;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'ck_usuarios_token_version_nao_negativo'
    ) THEN
        ALTER TABLE usuarios
            ADD CONSTRAINT ck_usuarios_token_version_nao_negativo
            CHECK (token_version >= 0);
    END IF;
END $$;
