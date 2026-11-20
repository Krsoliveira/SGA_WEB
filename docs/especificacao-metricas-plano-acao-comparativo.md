# Especificação — Métricas, plano de ação e comparativo entre visitas

Documento funcional de referência para evoluções pós-paridade do dashboard. Regras de implementação e impacto em schema/API devem ser refletidos no [ADR-0005](./adr/ADR-0005-metricas-plano-acao-comparativo-por-uuid.md). **Implementação de cálculos:** [`arquitetura-dominio-e-calculos.md`](./arquitetura-dominio-e-calculos.md). **Schema:** [`migracoes-flyway.md`](./migracoes-flyway.md).

- **Status:** Acordado (decisões §8, 2026-11-16)
- **Escopo desta fase:** decisões de domínio; código e migrações vêm em entregas fatiadas

## 1. Objetivos

1. **Plano de ação** obrigatório quando o relatório exigir correção formal (irregularidades, ressalvas, fraude).
2. **Nota do relatório** na escala **0 a 5**, com **pesos** por tipo de atividade (parametrizáveis e versionados com usuário e timestamp).
3. **Comparativo** entre relatórios da **mesma unidade** (filial), atividade a atividade, pela **mesma chave estável (UUID)**.
4. **Penalidade reforçada** em **reincidência**, reduzindo a nota do relatório atual (“duplo XX”).
5. Preparação para **hub de navegação**, **tipos de negócio**, **templates de atividades** e **trilha de auditoria** (seções 6 e 7).

## 2. Glossário

| Termo | Significado nesta spec |
|-------|-------------------------|
| **Relatório** | Registro `Auditoria` (fluxo EM_ELABORACAO → … → CONCLUIDO). |
| **Unidade** | Filial auditada (`filial_id` do relatório), salvo evolução futura de modelo. |
| **Atividade no relatório** | Linha de execução ligada ao relatório; origem pode ser POP/padrão ou avulsa. |
| **Atividade padrão (catálogo)** | Definição reutilizável com **UUID** imutável para correlação entre visitas. |
| **Situação da atividade** | Enum de domínio (`PENDENTE`, `SEM_IRREGULARIDADES`, …, `FRAUDE`). |
| **Plano de ação** | **Um por relatório**, não por atividade. |

## 3. Plano de ação (por relatório)

### 3.1 Gatilho

O relatório **exige** plano de ação quando existir **ao menos uma** atividade classificada em:

- `SEM_IRREGULARIDADES_COM_RESSALVA`
- `IRREGULARIDADE_LEVE` ou `IRREGULARIDADE_GRAVE`
- `FRAUDE`

(Alinhado aos campos já obrigatórios de não conformidade / recomendação nessas situações.)

### 3.2 Comportamento

- O plano de ação é **entidade 1:1 do relatório** (`Auditoria`).
- **Validação obrigatória** nas transições **`submeter`** (`EM_ELABORACAO` → `PENDENTE_REVISAO`) e **`concluir`** (`APROVADO` → `CONCLUIDO`) quando o gatilho (§3.1) estiver ativo.
- Campos mínimos (v1, todos obrigatórios se houver gatilho):
  - `descricao_acoes` — texto livre estruturado (ações comprometidas).
  - `prazo_alvo` — data.
  - `responsavel` — identificação do responsável (texto; evolução futura: vínculo opcional a usuário).
- O **comparativo** do relatório seguinte na mesma unidade usa evolução das situações (UUID) para medir execução do plano anterior (seção 5).

## 4. Nota do relatório (0 a 5)

### 4.1 Pré-condição (inegociável)

**Não é permitido** submeter, aprovar ou **concluir** relatório com qualquer atividade em situação `PENDENTE`.

- Isso estende e reforça a regra já existente na submissão (ADR-0002).
- A nota **só é calculada** quando **todas** as atividades do relatório possuem situação definitiva (≠ `PENDENTE`).
- `PENDENTE` **não** participa da fórmula; o fluxo **bloqueia** antes do cálculo.

### 4.2 Pontuação base por situação (acordado: escala linear)

| Situação | Pontos (0–5) |
|----------|----------------|
| `SEM_IRREGULARIDADES` | 5 |
| `SEM_IRREGULARIDADES_COM_RESSALVA` | 4 |
| `IRREGULARIDADE_LEVE` | 3 |
| `IRREGULARIDADE_GRAVE` | 1 |
| `FRAUDE` | 0 |
| `PENDENTE` | — (bloqueia fluxo; não entra no cálculo) |

### 4.3 Cálculo da nota

1. Considera apenas atividades **avaliadas nesta visita** (situação definitiva e **sem** flag `nao_realizada_nesta_visita`; ver §5.2).
2. Para cada atividade: `contribuição = pontuacao_base(situacao) × peso_catalogo`.
3. **Nota base** = média ponderada: `soma(contribuição) / soma(peso)` → arredondar para uma casa decimal, limitada ao intervalo **[0, 5]**.
4. Aplicar **ajuste de reincidência** (§5.3) sobre as contribuições afetadas; recalcular média se necessário; persistir **nota final** no snapshot de conclusão.

### 4.4 Pesos parametrizáveis

- Peso associado ao **tipo / catálogo** da atividade (não ao relatório).
- Alteração de peso **versionada**: valor, timestamp, usuário responsável; histórico consultável (requisito de interface administrativa).

### 4.5 Snapshot

- Ao atingir o marco **conclusão** (`CONCLUIDO`), persistir **nota final** e parâmetros usados (imutável para aquele relatório), para portfólio e auditoria.

## 5. Comparativo entre visitas (mesmo UUID, mesma unidade)

### 5.1 Escopo

- Comparar o relatório **atual** com o **último relatório concluído** da **mesma unidade** (`filial_id`), emparelhando atividades pelo **UUID do catálogo/padrão**.
- Objetivo: medir **evolução** e **reincidência** após plano de ação.

### 5.2 Casos de emparelhamento

| Caso | Descrição | Tratamento |
|------|-----------|------------|
| **A ↔ A** | UUID presente nos dois relatórios | Comparar situação anterior vs atual (§5.3). |
| **A → ausente** | UUID no anterior, linha não repetida no atual | Auditor marca **`nao_realizada_nesta_visita = true`**. **Não** conta na nota (§4.3). No comparativo: registro de lacuna, **sem** reincidência automática. |
| **Ausente → A** | UUID só no atual | Primeira execução ou retorno ao escopo; comparação futura passa a ser A ↔ A. |

**Modelo de dados (acordado):** flag booleana **`nao_realizada_nesta_visita`** na linha da atividade do relatório (rótulo de produto: “Não realizada nesta visita”).

`PENDENTE` continua proibido em finalização; a flag cobre **escopo da visita**, não falta de preenchimento.

### 5.3 Reincidência e “duplo XX” (acordado)

**Conjunto comparável:** `SEM_IRREGULARIDADES_COM_RESSALVA`, `IRREGULARIDADE_LEVE`, `IRREGULARIDADE_GRAVE`, `FRAUDE`.

**Ordem de severidade** (maior = pior): ressalva (1) < leve (2) < grave (3) < fraude (4).

**Reincidência:** em par A ↔ A, quando **ambas** as situações (anterior e atual) estão no conjunto comparável **e** `severidade(atual) ≥ severidade(anterior)` (manteve ou piorou).

**Duplo XX:** para cada atividade em reincidência, a parcela “penal” da contribuição usa fator **2×** sobre `(5 − pontuacao_base(atual))` antes da média ponderada (implementação exata no domínio, com testes de matriz).

**Melhora** (ex.: grave → leve): **sem** bônus na v1.

| Anterior → Atual | Reincidência? |
|------------------|---------------|
| Ressalva → Ressalva (ou pior) | Sim |
| Leve → Leve (ou pior) | Sim |
| Grave → Grave / Fraude | Sim |
| Grave → Leve / Sem irregularidades | Não |
| Fraude → qualquer melhora | Não (mas nota atual já é 0 na base) |

## 6. Roadmap de entregas

1. **Documentação** — esta spec + ADR-0005 (**concluído** em 2026-11-16).
2. **Identidade** — **próxima issue de código:** tipo de negócio, vínculo unidade–tipo, **UUID** em catálogo de atividades/padrões.
3. **Abertura de relatório** — herança de atividades padrão; atividades **avulsas** sem víncio permanente ao template da unidade.
4. **Plano de ação** — modelo, API, UI mínima, bloqueio em transições.
5. **Pesos versionados** — admin + domínio da nota 0–5.
6. **Comparativo** — serviço de leitura + aplicação de penalidades na nota.
7. **Hub / navbar** — rotas principais conforme módulos forem disponíveis.
8. **Trilha de auditoria operacional** — consulta de ações.

Cada etapa: **issue GitHub**, branch, PR, CI (ver `processo-entrega.md`).

## 7. Evoluções correlatas (notas do produto)

- Unidade atribuída a **tipo de negócio** (ex.: ADM, Logística).
- **Navbar** como hub de cadastros (unidade, usuários, atividades padrão).
- **Log de auditoria** amplo para ações administrativas e sensíveis.
- Atividades padrão por tipo de negócio; parametrização na interface.

## 8. Registro de decisões do produto (2026-11-16)

| Tema | Decisão |
|------|---------|
| Pontuação | Escala linear (tabela §4.2) |
| Plano de ação | Por relatório; bloqueio em **submeter** e **concluir**; campos enxutos (§3.2) |
| Não realizada na visita | Flag `nao_realizada_nesta_visita`; fora da nota; ≠ `PENDENTE` |
| Reincidência | Mesmo UUID; severidade mantida ou piora no conjunto comparável; fator **2×** (“duplo XX”) |
| Próximo código | **Fase 2 — identidade (tipo de negócio + UUID + unidade)** |

## 9. Pendências menores (não bloqueiam Fase 2)

- Texto de ajuda na UI e justificativa opcional para “não realizada nesta visita”.
- Peso padrão inicial do catálogo (ex.: `1.0`) na migração.
- Bônus por melhora significativa (pós-v1).