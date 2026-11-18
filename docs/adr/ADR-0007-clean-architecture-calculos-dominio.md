# ADR-0007: Clean Architecture e segregação de cálculos no domínio

- **Status:** Aceito
- **Data:** 2026-11-18
- **Guia:** [`../arquitetura-dominio-e-calculos.md`](../arquitetura-dominio-e-calculos.md)

## Contexto

Métricas (nota 0–5, comparativo UUID, reincidência, plano de ação) exigem fórmulas estáveis, auditáveis e testáveis. Concentrar cálculos em services, repositories ou handlers HTTP dificulta testes, duplica regras no frontend e viola a separação já adotada no SGA (`domain/policies.py`, máquina de estados no ADR-0002).

## Alternativas consideradas

1. **Cálculos em `services/` com helpers soltos:** menos arquivos, porém services inchados e fronteira domain/application borrada.
2. **Cálculos no PostgreSQL (views/funções):** performático para relatórios massivos; porém regras normativas ficam fora do Python testável e duplicam spec.
3. **Pacote `domain/metricas/` com funções puras + SOLID + testes unitários dedicados; services só orquestram:** alinha Clean Architecture e portfólio.

## Decisão

Adotar a **Alternativa 3**:

1. Todo cálculo ou matriz de negócio das métricas fica em **`app/domain/metricas/`** (ver guia).
2. **`policies.py`** mantém transições de estado, alcance e validações que não são fórmulas numéricas.
3. **Proibido** implementar nota, reincidência ou comparativo em routers, repositories ou SQL (salvo leitura de snapshot já calculado).
4. **SOLID** como critério obrigatório de review em PRs que tocam métricas ou plano de ação.
5. Frontend **não** é fonte de verdade para nota ou penalidades.

## Consequências

- **Positivas:** testes rápidos sem banco; spec ↔ código rastreável; narrativa de portfólio (Clean Architecture + DDD leve).
- **Negativas / Cuidados:** disciplina na criação de tipos de entrada; refatorar se cálculos surgirem fora de `domain/` em PRs futuros.
- **Implementação:** módulos `metricas/` entram com as issues das fases 4–6; estrutura e regras valem desde já para qualquer PR de domínio.

## Relação com outras decisões

- Métricas funcionais: [ADR-0005](./ADR-0005-metricas-plano-acao-comparativo-por-uuid.md).
- Schema: [ADR-0006](./ADR-0006-migracoes-banco-flyway.md).