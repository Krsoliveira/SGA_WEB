-- Fase 5: snapshot da nota 0–5 ao concluir o relatório.

ALTER TABLE auditorias
    ADD COLUMN nota_final NUMERIC(4, 1),
    ADD COLUMN nota_calculo_detalhe JSONB;

ALTER TABLE auditorias
    ADD CONSTRAINT ck_auditorias_nota_final_intervalo
    CHECK (nota_final IS NULL OR (nota_final >= 0 AND nota_final <= 5));