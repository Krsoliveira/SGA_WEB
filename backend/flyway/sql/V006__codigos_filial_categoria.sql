-- Código numérico sequencial (1, 2, 3…) para filiais e categorias — gerado pela API, não editável.

ALTER TABLE filiais ADD COLUMN codigo INTEGER;

WITH numerados AS (
    SELECT id, ROW_NUMBER() OVER (ORDER BY id) AS seq
    FROM filiais
)
UPDATE filiais f
SET codigo = numerados.seq
FROM numerados
WHERE f.id = numerados.id;

ALTER TABLE filiais ALTER COLUMN codigo SET NOT NULL;
CREATE UNIQUE INDEX uq_filiais_codigo ON filiais (codigo);

ALTER TABLE categorias ADD COLUMN codigo INTEGER;

WITH numerados AS (
    SELECT id, ROW_NUMBER() OVER (ORDER BY id) AS seq
    FROM categorias
)
UPDATE categorias c
SET codigo = numerados.seq
FROM numerados
WHERE c.id = numerados.id;

ALTER TABLE categorias ALTER COLUMN codigo SET NOT NULL;
CREATE UNIQUE INDEX uq_categorias_codigo ON categorias (codigo);