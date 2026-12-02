# Spec: Pendências da Unidade entre Visitas e Recuperação Financeira (V012)

- **Status**: Implementada
- **Data**: 2026-12-02
- **ADRs relacionados**: [ADR-0002](../adr/ADR-0002-maquina-de-estados-e-autorizacao-auditorias.md), [ADR-0006](../adr/ADR-0006-migracoes-banco-flyway.md)
- **Risco**: Alto (migração Flyway `V012`, novas tabelas `pendencias_unidade` e `recuperacoes_financeiras`, expansão aditiva de `/api/v1/dashboard/resumo`)

## Regras de negócio
- **RN-01** `filial_id` de uma pendência ou recuperação financeira é sempre derivado da auditoria pai no servidor (nunca aceito arbitrariamente do cliente).
- **RN-02** `atividade_origem_id` / `atividade_id`, quando informados, devem pertencer à auditoria pai (`422` caso contrário).
- **RN-03** Em `pendencias_unidade`, `situacao` aceita `ABERTA`, `EM_ANDAMENTO`, `SOLUCIONADA` e `REINCIDENTE`. Ao marcar como `SOLUCIONADA`, `data_solucao` é preenchida automaticamente com a data UTC atual se não fornecida.
- **RN-04** Em `recuperacoes_financeiras`, `valor` deve ser estritamente positivo (`> 0`, `NUMERIC(14,2)`), validado no Pydantic (`422`) e por `CHECK` no PostgreSQL 17.
- **RN-05** Todas as listagens (`GET /pendencias`, `GET /recuperacoes`) e KPIs (`GET /dashboard/resumo`) respeitam rigorosamente o alcance por objeto (anti-IDOR).
