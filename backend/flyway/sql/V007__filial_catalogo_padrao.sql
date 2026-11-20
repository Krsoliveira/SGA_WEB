-- Pacote de atividades padrão por unidade (filial).

CREATE TABLE filial_catalogo_padrao (
    filial_id INTEGER NOT NULL,
    catalogo_atividade_id INTEGER NOT NULL,
    criado_em TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT pk_filial_catalogo_padrao PRIMARY KEY (filial_id, catalogo_atividade_id),
    CONSTRAINT fk_filial_catalogo_filial_id FOREIGN KEY (filial_id)
        REFERENCES filiais (id) ON DELETE CASCADE,
    CONSTRAINT fk_filial_catalogo_catalogo_id FOREIGN KEY (catalogo_atividade_id)
        REFERENCES catalogo_atividades_padrao (id) ON DELETE CASCADE
);

CREATE INDEX ix_filial_catalogo_catalogo_id ON filial_catalogo_padrao (catalogo_atividade_id);

-- Unidades existentes: vincular todos os itens ativos do mesmo tipo de negócio da filial.
INSERT INTO filial_catalogo_padrao (filial_id, catalogo_atividade_id, criado_em)
SELECT f.id, cap.id, NOW()
FROM filiais f
INNER JOIN catalogo_atividades_padrao cap
    ON cap.tipo_negocio_id = f.tipo_negocio_id AND cap.ativa = TRUE
ON CONFLICT (filial_id, catalogo_atividade_id) DO NOTHING;