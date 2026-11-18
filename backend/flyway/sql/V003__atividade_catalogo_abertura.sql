-- Fase 3: vínculo de atividade de relatório ao catálogo (UUID e peso snapshot na abertura).

ALTER TABLE atividades_auditoria
    ADD COLUMN catalogo_atividade_id INTEGER,
    ADD COLUMN catalogo_atividade_uuid UUID,
    ADD COLUMN peso_catalogo NUMERIC(6, 3),
    ADD COLUMN nao_realizada_nesta_visita BOOLEAN NOT NULL DEFAULT FALSE;

ALTER TABLE atividades_auditoria
    ADD CONSTRAINT fk_atividades_auditoria_catalogo_atividade_id
    FOREIGN KEY (catalogo_atividade_id)
    REFERENCES catalogo_atividades_padrao (id) ON DELETE SET NULL;

ALTER TABLE atividades_auditoria
    ADD CONSTRAINT ck_atividades_auditoria_peso_catalogo_positivo
    CHECK (peso_catalogo IS NULL OR peso_catalogo > 0);

CREATE INDEX ix_atividades_auditoria_catalogo_uuid ON atividades_auditoria (catalogo_atividade_uuid);