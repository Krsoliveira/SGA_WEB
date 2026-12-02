# Spec: Planejamento Anual (Matriz Trimestral T1–T4) e Cronograma de Visitas (V013)

- **Status**: Implementada
- **Data**: 2026-12-02
- **ADRs relacionados**: [ADR-0002](../adr/ADR-0002-maquina-de-estados-e-autorizacao-auditorias.md), [ADR-0006](../adr/ADR-0006-migracoes-banco-flyway.md), [ADR-0007](../adr/ADR-0007-clean-architecture-calculos-dominio.md)
- **Risco**: Alto (migração Flyway `V013`, novas tabelas `planejamento_anual_unidade` e `cronograma_visitas`)

## Regras de negócio
- **RN-01** Metas anuais por filial (`t1_planejado`..`t4_planejado`) são `>= 0` e únicas por `(ano, filial_id)`.
- **RN-02** A matriz `GET /api/v1/planejamento-anual?ano=YYYY` calcula automaticamente `t1_realizado`..`t4_realizado` por filial a partir das auditorias concluídas/aprovadas daquele exercício (trimestre baseado em `data_inicio`) e calcula `total_planejado`, `total_realizado` e `percentual_execucao`.
- **RN-03** `calcular_dias_uteis(inicio, fim)` vive em `app/domain/calendario.py` (regra pura, seg–sex inclusive).
- **RN-04** Escrita em metas e cronograma (`PUT`, `POST`, `PATCH`, `DELETE`) é restrita a `ADMIN` e `MANAGER` (`403` para `AUDITOR`); leitura é permitida a qualquer usuário autenticado.
- **RN-05** Ao vincular `auditoria_id` em uma visita do cronograma, o servidor valida que a auditoria existe e pertence à mesma `filial_id` (`422` caso contrário).
