# Design System — SGA (Sistema de Gestão de Auditorias)

> Especificação de tokens semânticos, tipografia, acessibilidade (WCAG 2.2 AA) e padrões de interface da plataforma. `frontend/src/theme.ts` é a implementação executável destes tokens.

## 1. Posicionamento e princípios

- **Domínio:** auditoria interna, conformidade operacional (POPs) e rastreabilidade documental.
- **Tom visual:** sóbrio, preciso, denso na medida certa para leitura prolongada de relatórios e tabelas, sem animações decorativas (letreiro/ticker removido).
- **Acessibilidade mínima:** WCAG 2.2 nível AA (contraste de texto ≥ 4,5:1; elementos gráficos/bordas/foco ≥ 3:1; cor nunca como único indicador; navegação integral por teclado; reflow em 320 px).

## 2. Tokens semânticos de cor (tema claro corporativo)

| Token semântico | Valor | Papel na interface |
|---|---|---|
| `primary.main` / `primary.dark` / `primary.light` | `#1E40AF` / `#1E3A8A` / `#DBEAFE` | Ação primária única por tela, link, item ativo, foco |
| `secondary.main` | `#0F766E` | Ação secundária complementar |
| `background.default` / `background.paper` | `#F8FAFC` / `#FFFFFF` | Fundo da aplicação / superfícies de cards, tabelas e diálogos |
| `surface.sidebar` | `#0F172A` | Navegação lateral fixa (248 px em desktop, drawer no mobile) |
| `text.primary` / `text.secondary` | `#0F172A` / `#475569` | Conteúdo principal (contraste > 15:1) / rótulos e metadados (contraste > 7:1) |
| `divider` | `rgba(15, 23, 42, 0.10)` | Bordas sutis de cards e células (`elevation: 0` por padrão) |
| `success.main` / `success.dark` | `#059669` / `#065F46` | Aprovado, Sem irregularidades |
| `warning.main` / `warning.dark` | `#D97706` / `#92400E` | Pendente de revisão, Ressalva |
| `error.main` / `error.dark` | `#DC2626` / `#991B1B` | Rejeição, Irregularidade leve/grave, Fraude, ação destrutiva |
| `info.main` / `info.dark` | `#2563EB` / `#1D4ED8` | Em elaboração, informação neutra |

**Badges de Status da Auditoria e Situação da Atividade:**
Sempre compostos por **ponto/ícone + rótulo textual** sobre fundo suave `alpha(cor, 0.12)` e texto no tom `.dark` correspondente (garantindo contraste AA ≥ 4,5:1).
- Auditoria: `Em elaboração` (`info`), `Pendente de revisão` (`warning`), `Aprovado` (`success`), `Concluído` (`neutral/slate #334155`).
- Atividade: `Pendente` (`neutral`), `Sem irregularidades` (`success`), `Com ressalva` (`warning`), `Irregularidade leve` (`warning/error`), `Irregularidade grave` (`error`), `Fraude` (`error` + ícone de alerta).

## 3. Tipografia, escala e layout

- **Fonte:** `"Inter", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`.
- **Números tabulares:** `font-variant-numeric: tabular-nums` obrigatório em códigos de relatório (`2026.0001`), datas, contadores de KPI e colunas numéricas.
- **Pesos permitidos:** `400` (corpo), `600` (rótulos, cabeçalhos de seção/tabela, botões), `700` (títulos de página e números de KPI).
- **Grade espacial:** base `8 px` (`4 px` apenas para ajustes internos de chip/célula compacta). Raio padrão `8 px`.
- **Larguras-alvo:** verificação obrigatória em `1440 px`, `1280 px`, `1920 px`, `768 px` e reflow sem barra horizontal da página em `320 px` (tabelas rolam no próprio contêiner).

## 4. Padrões obrigatórios de tela e componentes

1. **KPIs do Dashboard clicáveis:** cada contador (`Total`, `Em elaboração`, `Pendente de revisão`, `Aprovados`, `Concluídos`) filtra diretamente a listagem correspondente, mantendo a contagem 100% consistente com a tabela.
2. **Estados explícitos em toda consulta:**
   - *Carregando:* `Skeleton` preservando a geometria da página (sem salto de CLS).
   - *Vazio inicial:* explicação clara da tela + botão primário para iniciar a primeira ação.
   - *Vazio por filtro:* informa que os filtros atuais não retornaram registros + botão "Limpar filtros".
   - *Erro:* `Alert` em linguagem do usuário com opção de tentar novamente (lendo `detail` do RFC 9457 ou tempo de espera do `429`).
   - *Sem permissão:* tela/estado informativo sem expor dados restritos.
3. **Formulários e ações destrutivas:**
   - Rótulo sempre visível; validação ao sair do campo e no submit; erros inline no campo e erro geral no topo sem apagar o que foi digitado.
   - Botão de envio com verbo + objeto ("Iniciar auditoria", "Submeter para revisão", "Registrar atividade"), desabilitado e no gerúndio ("Salvando…") durante a requisição.
   - Exclusão ou rejeição exige diálogo acessível (`aria-labelledby`, foco preso, `Esc` fecha) nomeando explicitamente o objeto e a consequência.
4. **Internacionalização preparada:** datas e números formatados exclusivamente via `Intl.DateTimeFormat` / `Intl.NumberFormat` em módulo utilitário centralizado (`utils/formatacao.ts`), instantes em UTC no transporte e mensagens desacopladas de concatenação manual.

