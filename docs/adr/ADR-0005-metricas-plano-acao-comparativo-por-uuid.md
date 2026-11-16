# ADR-0005: Métricas (nota 0–5), plano de ação por relatório e comparativo por UUID

- **Status:** Aceito (produto, 2026-11-16)
- **Data:** 2026-11-16
- **Spec detalhada:** [`../especificacao-metricas-plano-acao-comparativo.md`](../especificacao-metricas-plano-acao-comparativo.md)

## Contexto

O roadmap pós-dashboard exige métricas comparáveis entre visitas à mesma unidade, plano de ação formal quando houver não conformidades relevantes, e identidade estável das atividades para evolução no tempo. O modelo atual (POP por categoria na abertura, situações por atividade, sem nota nem plano de ação agregado) não cobre esses objetivos.

## Alternativas consideradas

1. **Plano de ação por atividade:** fragmenta responsabilidade; rejeitado pelo produto.
2. **Comparativo por descrição textual da atividade:** instável entre relatórios; rejeitado.
3. **Plano de ação por relatório + comparativo por UUID de catálogo + nota 0–5 com pesos versionados + bloqueio total de `PENDENTE` em finalização:** alinha ao fluxo atual e ao portfólio.

## Decisão

Adotar a **Alternativa 3** conforme a spec vinculada:

1. Plano de ação **por relatório**, com validação em **submeter** e **concluir** quando o gatilho estiver ativo.
2. Nota **0 a 5**, linear por situação; proibido finalizar com `PENDENTE`.
3. Pesos versionados no catálogo de atividades.
4. Comparativo por **UUID** na mesma unidade; flag `nao_realizada_nesta_visita`.
5. Reincidência com penalidade **×2** (“duplo XX”).
6. Implementação **fatiada**; próxima entrega: **Fase 2 (identidade)**.

## Consequências

- **Positivas:** base clara para issues, testes de domínio e narrativa de portfólio.
- **Negativas / Cuidados:** migrações e convivência temporária com POP/categoria; API `/v1` cresce por acréscimo.
- **Próximo passo:** issue **Fase 2 — tipo de negócio, UUID no catálogo e vínculo unidade**.