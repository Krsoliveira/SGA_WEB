# Spec: Revisão Item a Item por Atividade (Anotações Revisor × Auditor — V011)

- **Status**: Implementada
- **Data**: 2026-12-02
- **ADRs relacionados**: [ADR-0002](../adr/ADR-0002-maquina-de-estados-e-autorizacao-auditorias.md), [ADR-0006](../adr/ADR-0006-migracoes-banco-flyway.md)
- **Risco**: Alto (migração Flyway `V011`, nova tabela `atividade_anotacoes_revisao`, 5 novos endpoints sob `/api/v1/auditorias/{id}/atividades/{id}/anotacoes` com controle RBAC + anti-IDOR)

## Problema
A revisão de relatórios contava apenas com o texto geral `notas_revisao` na rejeição do relatório inteiro. Para espelhar o controle fino do SIAI (`RelatorioAtividadeAnotacao`), o revisor precisa registrar apontamentos vinculados a cada atividade individual, permitir resposta estruturada do auditor, controlar o fechamento (`ABERTA → RESPONDIDA → SANADA`) e registrar confirmação de leitura.

## Regras de negócio
- **RN-01** Apenas `MANAGER` ou `ADMIN` com alcance sobre a auditoria pai podem criar uma anotação (`POST .../anotacoes`) ou marcá-la como `SANADA` (`POST .../sanar`). `AUDITOR` recebe `403`.
- **RN-02** O auditor responsável (`realizado_por_id`), seu `MANAGER` ou `ADMIN` (com alcance anti-IDOR) podem responder uma anotação (`PATCH .../responder`), preenchendo `obs_auditor`, `respondido_por_id`, `respondido_em` e alterando `situacao` para `RESPONDIDA`.
- **RN-03** Qualquer usuário com alcance sobre a auditoria pai pode marcar uma anotação como lida (`POST .../marcar-lida`), gravando `lido_por_id` e `lido_em` (UTC).
- **RN-04** Relatórios em estado `CONCLUIDO` são imutáveis: criação, resposta e marcação como sanada retornam `409`/`422` fora dos estados permitidos.
- **RN-05** `AtividadeOutput` expõe `anotacoes_abertas_count` (status != `SANADA`) e `anotacoes_nao_lidas_count` (`lido_em IS NULL`), carregadas via `selectinload` (zero N+1).
