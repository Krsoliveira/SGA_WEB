# Spec: Painel de Evidências (UI) e PDF Executivo no Padrão SIAI (8 Colunas)

- **Status**: Implementada
- **Data**: 2026-12-01
- **Issues**: #4 e #5
- **ADRs relacionados**: [ADR-0002](../adr/ADR-0002-maquina-de-estados-e-autorizacao-auditorias.md), [ADR-0003](../adr/ADR-0003-seguranca-autenticacao-erros-e-uploads.md)
- **Risco**: Normal (sem migração de banco e sem alteração de contrato público; evolução do layout ReportLab em `relatorio_pdf.py` e nova UI de evidências/download em `AuditoriaDetalhePage`)

## Problema
Os endpoints seguros de anexos (`POST /anexos`, `GET /anexos/{id}/download`, `DELETE /anexos/{id}`) e de PDF (`GET /auditorias/{id}/pdf`) já existiam no backend, mas ainda não tinham interface em `AuditoriaDetalhePage.tsx` (Issues #4 e #5). Além disso, o PDF gerado por `relatorio_pdf.py` ainda não incluía a capa completa do SIAI (gestor da unidade, UF/centro de custo, texto introdutório, sugestões, equipe participante, assinatura com cargo funcional), a tabela executiva com as **8 colunas oficiais**, a nota `0–5` nem o plano de ação.

## Critérios de aceite
- **CA-01 (PDF Executivo SIAI):** `GET /api/v1/auditorias/{id}/pdf` gera PDF em paisagem (`A4` landscape para acomodar confortavelmente as 8 colunas oficiais) contendo capa com Filial/Cidade/UF/Gestor/Centro de Custo, Texto Introdutório, Nota Final (`0–5`), Tabela "RESUMO DOS TESTES REALIZADOS" com as 8 colunas (`Nº`, `Atividade`, `Testes realizados`, `Extensão dos exames`, `Critério de amostragem`, `Período`, `Sit.`, `Observação / Resumo`), detalhamento de Não Conformidades/Recomendações, Sugestões & Orientações, Plano de Ação e Assinatura com Cargo Funcional + Equipe Participante, tudo com escape XML seguro.
- **CA-02 (UI de Evidências e Download PDF):** Em `AuditoriaDetalhePage.tsx`, o usuário consegue:
  1. Baixar o **PDF Executivo** via botão no cabeçalho (download autenticado `Bearer` → Blob).
  2. Visualizar a lista de evidências anexadas (nome, tipo, tamanho formatado, data), fazer download autenticado de qualquer anexo, e — exclusivamente quando `EM_ELABORACAO` — enviar novos arquivos (PDF, PNG, JPEG, WEBP, XLSX, DOCX, máx. 10 MB) e excluir anexos com diálogo de confirmação acessível.
