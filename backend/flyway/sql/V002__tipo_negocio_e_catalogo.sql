-- V002__tipo_negocio_e_catalogo.sql
-- Issue #12: tipos de negócio, vínculo em filiais, catálogo com UUID e histórico de peso.

CREATE TABLE tipos_negocio (
    id SERIAL NOT NULL,
    codigo VARCHAR(30) NOT NULL,
    nome VARCHAR(120) NOT NULL,
    ativa BOOLEAN NOT NULL,
    criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT pk_tipos_negocio PRIMARY KEY (id),
    CONSTRAINT uq_tipos_negocio_codigo UNIQUE (codigo),
    CONSTRAINT uq_tipos_negocio_nome UNIQUE (nome)
);

INSERT INTO tipos_negocio (codigo, nome, ativa, criado_em)
VALUES ('GERAL', 'Geral', TRUE, NOW());

ALTER TABLE filiais ADD COLUMN tipo_negocio_id INTEGER;

UPDATE filiais
SET tipo_negocio_id = (SELECT id FROM tipos_negocio WHERE codigo = 'GERAL')
WHERE tipo_negocio_id IS NULL;

ALTER TABLE filiais ALTER COLUMN tipo_negocio_id SET NOT NULL;

ALTER TABLE filiais
    ADD CONSTRAINT fk_filiais_tipo_negocio_id_tipos_negocio
    FOREIGN KEY (tipo_negocio_id) REFERENCES tipos_negocio (id) ON DELETE RESTRICT;

CREATE INDEX ix_filiais_tipo_negocio_id ON filiais (tipo_negocio_id);

CREATE TABLE catalogo_atividades_padrao (
    id SERIAL NOT NULL,
    uuid UUID NOT NULL,
    tipo_negocio_id INTEGER NOT NULL,
    titulo VARCHAR(300) NOT NULL,
    descricao TEXT,
    peso NUMERIC(6, 3) NOT NULL DEFAULT 1.0,
    ativa BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    atualizado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT pk_catalogo_atividades_padrao PRIMARY KEY (id),
    CONSTRAINT uq_catalogo_atividades_padrao_uuid UNIQUE (uuid),
    CONSTRAINT fk_catalogo_atividades_tipo_negocio_id FOREIGN KEY (tipo_negocio_id)
        REFERENCES tipos_negocio (id) ON DELETE RESTRICT,
    CONSTRAINT ck_catalogo_atividades_peso_positivo CHECK (peso > 0)
);

CREATE INDEX ix_catalogo_atividades_padrao_tipo_negocio_id ON catalogo_atividades_padrao (tipo_negocio_id);
CREATE INDEX ix_catalogo_atividades_padrao_ativa ON catalogo_atividades_padrao (ativa);

CREATE TABLE catalogo_atividade_peso_historico (
    id SERIAL NOT NULL,
    catalogo_atividade_id INTEGER NOT NULL,
    peso_anterior NUMERIC(6, 3) NOT NULL,
    peso_novo NUMERIC(6, 3) NOT NULL,
    alterado_por_id INTEGER NOT NULL,
    alterado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT pk_catalogo_atividade_peso_historico PRIMARY KEY (id),
    CONSTRAINT fk_cat_peso_historico_catalogo FOREIGN KEY (catalogo_atividade_id)
        REFERENCES catalogo_atividades_padrao (id) ON DELETE CASCADE,
    CONSTRAINT fk_cat_peso_historico_usuario FOREIGN KEY (alterado_por_id)
        REFERENCES usuarios (id) ON DELETE RESTRICT
);

CREATE INDEX ix_cat_peso_historico_catalogo_id ON catalogo_atividade_peso_historico (catalogo_atividade_id);