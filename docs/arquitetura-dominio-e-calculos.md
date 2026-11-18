# Domínio, cálculos e Clean Architecture — SGA

Norma para **regras de negócio puras**, em especial **métricas** (nota 0–5, reincidência, plano de ação, comparativo por UUID). Complementa [`arquitetura-e-principios.md`](./arquitetura-e-principios.md), [ADR-0005](./adr/ADR-0005-metricas-plano-acao-comparativo-por-uuid.md) e [ADR-0007](./adr/ADR-0007-clean-architecture-calculos-dominio.md).

## 1. Regra de ouro

> **Nenhum cálculo de negócio em** `api/`, `repositories/`, `models/` **ou** `schemas/`.

- **Domain** (`app/domain/`): funções e tipos puros, testáveis sem banco nem HTTP.
- **Services**: orquestram I/O, chamam domain, persistem, auditar.
- **Repositories**: SQL parametrizado; retornam entidades/DTOs de leitura; **sem** `if` de regra de métrica.

## 2. Estrutura alvo do domínio

```text
backend/app/domain/
├── enums.py                 # enums e conjuntos (ex.: SITUACOES_QUE_EXIGEM_PLANO_ACAO)
├── policies.py              # autorização, transições de estado, validações transversais
├── pop_policies.py
└── metricas/                # cálculos e políticas de métricas (sem I/O)
    ├── __init__.py
    ├── pontuacao.py         # situação → pontos 0–5 (tabela da spec)
    ├── plano_acao.py        # gatilho por relatório, validação de campos
    ├── comparativo.py       # emparelhamento UUID, severidade, lacunas de visita
    ├── reincidencia.py      # duplo XX, matriz situação × situação
    └── nota_relatorio.py    # média ponderada, snapshot imutável (tipos de entrada/saída)
```

Módulos **metricas/** nascem na implementação das fases 4–6; até lá, enums e políticas atuais permanecem em `policies.py`.

## 3. O que cada módulo de métricas faz (contrato conceitual)

| Módulo | Entrada (tipos puros) | Saída | Spec |
|--------|------------------------|-------|------|
| `pontuacao` | `SituacaoAtividade` | `Decimal` ou `float` em [0, 5] | §4.2 |
| `plano_acao` | situações das atividades, dados do plano | `bool` exige / erros de domínio | §3 |
| `comparativo` | pares UUID + situações + flags visita | eventos de evolução / lacuna | §5.2 |
| `reincidencia` | severidade anterior e atual | penalidade multiplicador 2× | §5.3 |
| `nota_relatorio` | lista `(pontos, peso, penalidade?)` | nota final + detalhe auditável | §4.3 |

Funções **não** recebem `Session`, `Request`, nem modelos SQLAlchemy — apenas tipos primitivos, dataclasses ou protocolos definidos no próprio `domain/`.

## 4. Fluxo no caso de uso (ex.: concluir relatório)

1. **Service** carrega dados (repo).
2. **Domain** `validar_transicao_conclusao` + `exigir_sem_pendente` + `plano_acao.exigir_preenchido`.
3. **Domain** `nota_relatorio.calcular(...)`.
4. **Service** persiste snapshot da nota e chama trilha.
5. **Router** só mapeia HTTP ↔ DTO.

## 5. SOLID no SGA (obrigatório em review)

| Princípio | Aplicação concreta |
|-----------|-------------------|
| **S** | `nota_relatorio` não valida JWT; `policies` não calcula média. Um arquivo = um motivo de mudança. |
| **O** | Nova regra de penalidade = novo função ou estratégia em `reincidencia.py`, não `if` em `auditorias_service.py`. |
| **L** | Subtipos de portas (se existirem) não enfraquecem contratos; preferir composição. |
| **I** | Repositórios expõem consultas necessárias, não “faça tudo”. |
| **D** | Services dependem de funções de domain e abstrações de persistência, não de detalhes SQL nos routers. |

Violação habitual a **rejeitar no PR**: `pontuacao` duplicada no frontend como fonte de verdade; média calculada no SQL; nota na migration.

## 6. Testes

- **`tests/domain/`** (ou `tests/test_metricas_*.py`): 100% dos caminhos de cálculo e matriz de reincidência, sem banco.
- **Integração**: services com Postgres garantem persistência e endpoints; não repetir toda matriz se domain já cobriu.

## 7. Frontend

- Exibir nota e estados; **não** recalcular nota oficial para decisão de fluxo.
- Pode espelhar tabela 0–5 só para preview UX se API expuser rascunho; valor gravado = sempre o do servidor.

## 8. Definição de pronto (feature com métrica)

- [ ] Lógica em `domain/metricas/` (ou `policies` se transversal).
- [ ] Testes unitários de domain sem I/O.
- [ ] Service fino; router sem regra.
- [ ] Migração Flyway `V…` se houver schema (ver [`migracoes-flyway.md`](./migracoes-flyway.md)).