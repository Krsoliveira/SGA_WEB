# ADR-0002: Máquina de estados imutável, numeração persistida e autorização por objeto nas auditorias

- **Status:** Aceito
- **Data:** 2026-11-03

## Contexto

No sistema legado:
1. Qualquer usuário autenticado podia enviar `status` arbitrário em `/relatorio/<id>/editar`, pulando a aprovação gerencial.
2. Qualquer usuário autenticado visualizava, alterava atividades, anexava evidências e baixava arquivos de relatórios de outros auditores e até de relatórios já `Concluído`.
3. A propriedade `numero_relatorio_display` calculava `f"{datetime.now().year}.{self.id:03d}"` dinamicamente, alterando o identificador de todos os relatórios antigos na virada do ano.
4. A exclusão física de POPs falhava ou ameaçava a integridade histórica quando já havia auditorias vinculadas.

## Alternativas consideradas

1. **Apenas esconder botões no frontend e restringir rotas por papel (`role_required`):** insuficiente, pois não impede IDOR entre auditores, autoaprovação nem edição fora de estado via API.
2. **Máquina de estados explícita no domínio + autorização por objeto/alcance no servidor + numeração persistida na abertura:** regras verificadas antes de qualquer mutação, com endpoints específicos por transição e trilha de auditoria.

## Decisão

Adotar a **Alternativa 2**:
1. **Transições fechadas de Relatório (`Auditoria`):**
   - `EM_ELABORACAO` → `PENDENTE_REVISAO` (`submeter`): exige ao menos uma atividade e zero atividades `PENDENTE`.
   - `PENDENTE_REVISAO` → `APROVADO` (`aprovar`): exige `MANAGER` ou `ADMIN` distinto do auditor responsável (`realizado_por_id`), garantindo segregação de funções (com exceção explícita apenas para `ADMIN` quando devidamente justificada e auditada).
   - `PENDENTE_REVISAO` → `EM_ELABORACAO` (`rejeitar`): exige `MANAGER` ou `ADMIN` e `notas_revisao` preenchidas.
   - `APROVADO` → `CONCLUIDO` (`concluir`): exige `contexto_apresentacao` preenchido.
2. **Imutabilidade fora de elaboração:** atividades e anexos só aceitam criação, alteração ou exclusão enquanto o relatório está em `EM_ELABORACAO`.
3. **Autorização por objeto:** `AUDITOR` opera exclusivamente sobre relatórios em que é o responsável; `MANAGER` opera sobre relatórios seus e de sua equipe; `ADMIN` possui visão global. A mesma regra governa o download de anexos e a geração de PDF.
4. **Numeração persistida:** gravar `codigo_relatorio` (ex.: `2026.0001`) e `criado_em` (UTC) no banco no instante da criação.
5. **Arquivamento de POPs:** substituir deleção física de POP publicado/utilizado pela transição para `ARQUIVADO`, preservando a rastreabilidade histórica das auditorias.

## Consequências

- **Positivas:** integridade auditável do fluxo operacional, eliminação de IDOR e de bypass de aprovação, e estabilidade permanente dos números de relatório emitidos em PDF.
- **Negativas / Cuidados:** testes de integração precisam cobrir toda a matriz `papel × dono/equipe × estado atual × transição`.

