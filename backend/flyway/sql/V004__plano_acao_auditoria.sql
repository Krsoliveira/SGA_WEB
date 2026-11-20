-- Fase 4: plano de ação 1:1 com o relatório de auditoria.

ALTER TABLE auditorias
    ADD COLUMN plano_descricao_acoes TEXT,
    ADD COLUMN plano_prazo_alvo DATE,
    ADD COLUMN plano_responsavel VARCHAR(200);