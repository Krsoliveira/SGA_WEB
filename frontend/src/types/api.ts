export type Role = 'ADMIN' | 'MANAGER' | 'AUDITOR'

export type StatusAuditoria =
  | 'EM_ELABORACAO'
  | 'PENDENTE_REVISAO'
  | 'APROVADO'
  | 'CONCLUIDO'

export type SituacaoAtividade =
  | 'PENDENTE'
  | 'SEM_IRREGULARIDADES'
  | 'SEM_IRREGULARIDADES_COM_RESSALVA'
  | 'IRREGULARIDADE_LEVE'
  | 'IRREGULARIDADE_GRAVE'
  | 'FRAUDE'

export interface UsuarioOutput {
  id: number
  codigo: string
  nome_completo: string
  username: string
  role: Role
  ativo: boolean
  gerente_id: number | null
  cargo_funcional?: string | null
  data_admissao?: string | null
  criado_em: string
}

export interface TokenResponse {
  access_token: string
  token_type: 'bearer'
  expires_in: number
  usuario: UsuarioOutput
}

export interface ProblemDetails {
  detail?: string
  title?: string
  status?: number
}

export type SituacaoPendencia = 'ABERTA' | 'EM_ANDAMENTO' | 'SOLUCIONADA' | 'REINCIDENTE'

export interface DashboardResumo {
  total: number
  em_elaboracao: number
  pendente_revisao: number
  aprovado: number
  concluido: number
  pendencias_abertas?: number
  total_recuperado?: string | number
}

export interface PendenciaOutput {
  id: number
  filial_id: number
  filial_nome: string
  auditoria_origem_id: number
  auditoria_origem_codigo: string
  atividade_origem_id: number | null
  auditoria_solucao_id: number | null
  auditoria_solucao_codigo: string | null
  descricao: string
  evolucao: string | null
  situacao: SituacaoPendencia
  reincidente: boolean
  data_solucao: string | null
  criado_por_id: number
  criado_por_nome: string
  criado_em: string
  atualizado_em: string
}

export interface PendenciaCreateBody {
  descricao: string
  atividade_origem_id?: number | null
  reincidente?: boolean
}

export interface PendenciaUpdateBody {
  evolucao?: string | null
  situacao?: SituacaoPendencia | null
  reincidente?: boolean | null
  auditoria_solucao_id?: number | null
  data_solucao?: string | null
}

export interface RecuperacaoOutput {
  id: number
  filial_id: number
  filial_nome: string
  auditoria_id: number
  auditoria_codigo: string
  atividade_id: number | null
  valor: string | number
  data_recuperacao: string
  descricao: string
  registrado_por_id: number
  registrado_por_nome: string
  criado_em: string
  atualizado_em: string
}

export interface RecuperacaoCreateBody {
  valor: number | string
  data_recuperacao: string
  descricao: string
  atividade_id?: number | null
}

export interface FilialCatalogoItem {
  catalogo_atividade_id: number
  obrigatoria: boolean
}

export interface FilialOutput {
  id: number
  codigo: number
  nome: string
  cidade: string
  uf?: string | null
  gestor_nome?: string | null
  gestor_tratamento?: string | null
  centro_custo?: string | null
  tipo_negocio_id: number
  catalogo_padrao_ids?: number[]
  catalogo_itens?: FilialCatalogoItem[]
  ativa: boolean
  criado_em: string
}

export interface TipoNegocioOutput {
  id: number
  codigo: string
  nome: string
  ativa: boolean
  criado_em: string
}

export interface CatalogoAtividadePadraoOutput {
  id: number
  uuid: string
  tipo_negocio_id: number
  titulo: string
  descricao: string | null
  peso: string
  ativa: boolean
  versao?: number
  objetivo?: string | null
  risco?: string | null
  norma?: string | null
  sistema?: string | null
  passo_a_passo?: string | null
  teste_modelo?: string | null
  extensao_modelo?: string | null
  criterio_modelo?: string | null
  observacao_modelo?: string | null
  criado_em: string
  atualizado_em: string
}

export interface CatalogoVersaoHistoricoOutput {
  id: number
  catalogo_atividade_id: number
  versao: number
  titulo: string
  descricao: string | null
  objetivo: string | null
  risco: string | null
  norma: string | null
  sistema: string | null
  passo_a_passo: string | null
  teste_modelo: string | null
  extensao_modelo: string | null
  criterio_modelo: string | null
  observacao_modelo: string | null
  alterado_por_id: number
  alterado_em: string
}

export interface CatalogoPesoHistoricoOutput {
  id: number
  catalogo_atividade_id: number
  peso_anterior: string
  peso_novo: string
  alterado_por_id: number
  alterado_em: string
}

export interface CategoriaOutput {
  id: number
  codigo: number
  nome: string
  ativa: boolean
  criado_em: string
}

export interface PlanoAcaoOutput {
  exigido: boolean
  descricao_acoes: string | null
  prazo_alvo: string | null
  responsavel: string | null
}

export interface ColaboradorEquipeOutput {
  id: number
  codigo: string
  nome_completo: string
  cargo_funcional: string | null
}

export type SituacaoAnotacaoRevisao = 'ABERTA' | 'RESPONDIDA' | 'SANADA'

export interface AnotacaoRevisaoOutput {
  id: number
  atividade_id: number
  revisor_id: number
  revisor_nome: string
  obs_revisor: string
  obs_auditor: string | null
  respondido_por_id: number | null
  respondido_por_nome: string | null
  respondido_em: string | null
  situacao: SituacaoAnotacaoRevisao
  lido_por_id: number | null
  lido_por_nome: string | null
  lido_em: string | null
  criado_em: string
  atualizado_em: string
}

export interface AtividadeAuditoria {
  id: number
  atividade_desc: string
  situacao: SituacaoAtividade
  catalogo_atividade_uuid: string | null
  nao_realizada_nesta_visita: boolean
  testes_realizados?: string | null
  extensao_exames?: string | null
  criterio_amostragem?: string | null
  periodo_abrangido?: string | null
  periodo_inicio?: string | null
  periodo_fim?: string | null
  horas_gastas?: string | number | null
  observacao_resumo?: string | null
  nao_conformidade: string | null
  recomendacao: string | null
  anotacoes_abertas_count?: number
  anotacoes_nao_lidas_count?: number
}

export type AtividadeOutput = AtividadeAuditoria

export interface VisitaAnteriorAtividadeOutput {
  auditoria_id: number
  codigo_relatorio: string
  data_inicio: string
  data_final?: string | null
  status?: StatusAuditoria
  situacao: SituacaoAtividade
  nao_realizada_nesta_visita?: boolean
  testes_realizados?: string | null
  extensao_exames?: string | null
  criterio_amostragem?: string | null
  periodo_abrangido?: string | null
  periodo_inicio?: string | null
  periodo_fim?: string | null
  horas_gastas?: string | number | null
  observacao_resumo?: string | null
  nao_conformidade?: string | null
  recomendacao?: string | null
}

export interface HistoricoVisitasAtividadeOutput {
  atividade_id: number
  catalogo_atividade_uuid: string | null
  visitas?: VisitaAnteriorAtividadeOutput[]
  ultima_visita?: VisitaAnteriorAtividadeOutput | null
  penultima_visita?: VisitaAnteriorAtividadeOutput | null
}

export interface ItemComparativoVisita {
  catalogo_uuid: string
  tipo: string
  reincidencia: boolean
  situacao_anterior: SituacaoAtividade | null
  situacao_atual: SituacaoAtividade | null
  nao_realizada_nesta_visita: boolean
}

export interface ComparativoVisitaOutput {
  auditoria_id: number
  filial_id: number
  auditoria_anterior_id: number | null
  auditoria_anterior_codigo: string | null
  itens: ItemComparativoVisita[]
}

export interface PlanoAcaoUpdateBody {
  descricao_acoes: string
  prazo_alvo: string
  responsavel: string
}

export interface AtividadeUpdateBody {
  atividade_desc?: string
  testes_realizados?: string | null
  extensao_exames?: string | null
  criterio_amostragem?: string | null
  periodo_abrangido?: string | null
  periodo_inicio?: string | null
  periodo_fim?: string | null
  horas_gastas?: number | string | null
  observacao_resumo?: string | null
  situacao?: SituacaoAtividade
  nao_realizada_nesta_visita?: boolean
  nao_conformidade?: string | null
  recomendacao?: string | null
}

export interface AtividadeCatalogoIncluirBody {
  catalogo_atividade_id: number
  perpetuar_na_unidade: boolean
}

export interface AtividadeCreateBody {
  atividade_desc: string
  testes_realizados?: string | null
  extensao_exames?: string | null
  criterio_amostragem?: string | null
  periodo_abrangido?: string | null
  periodo_inicio?: string | null
  periodo_fim?: string | null
  horas_gastas?: number | string | null
  observacao_resumo?: string | null
  nao_conformidade?: string | null
  recomendacao?: string | null
  situacao?: SituacaoAtividade
}

export interface AuditoriaResumo {
  id: number
  codigo_relatorio: string
  status: StatusAuditoria
  categoria_id: number
  categoria_nome: string
  filial_id: number
  filial_nome: string
  realizado_por_id: number
  realizado_por_nome: string
  data_inicio: string
  data_final: string | null
  criado_em: string
  nota_final: string | null
}

export interface AnexoAuditoria {
  id: number
  auditoria_id: number
  enviado_por_id: number
  nome_original: string
  content_type: string
  tamanho_bytes: number
  criado_em: string
}

export interface AuditoriaDetalhe extends AuditoriaResumo {
  ano_exercicio: number
  numero_sequencial: number
  aprovado_por_id: number | null
  notas_revisao: string | null
  contexto_apresentacao: string | null
  texto_introdutorio?: string | null
  sugestoes_orientacoes?: string | null
  equipe_participante?: ColaboradorEquipeOutput[]
  nota_calculo_detalhe: Record<string, unknown> | null
  plano_acao: PlanoAcaoOutput
  atualizado_em: string
  concluido_em: string | null
  atividades: AtividadeAuditoria[]
  anexos: AnexoAuditoria[]
}

export type AuditoriaDetalheOutput = AuditoriaDetalhe

export interface AuditoriaUpdateBody {
  data_inicio?: string | null
  data_final?: string | null
  texto_introdutorio?: string | null
  sugestoes_orientacoes?: string | null
  equipe_participante_ids?: number[]
}

export interface AuditoriaCreateBody {
  categoria_id: number
  filial_id: number
  data_inicio: string
  data_prevista_termino?: string
  catalogo_somente_auditoria_ids?: number[]
  catalogo_perpetuar_unidade_ids?: number[]
  realizado_por_id?: number
}

export interface PaginaResponse<T> {
  items: T[]
  total: number
  page: number
  size: number
  total_pages: number
}

export type SituacaoCronograma =
  | 'PLANEJADA'
  | 'EM_EXECUCAO'
  | 'REALIZADA'
  | 'ADIADA'
  | 'CANCELADA'

export interface LinhaPlanejamentoAnualOutput {
  filial_id: number
  filial_codigo: number
  filial_nome: string
  filial_uf: string | null
  ano: number
  t1_planejado: number
  t1_realizado: number
  t2_planejado: number
  t2_realizado: number
  t3_planejado: number
  t3_realizado: number
  t4_planejado: number
  t4_realizado: number
  total_planejado: number
  total_realizado: number
  percentual_execucao: number | string
  observacao: string | null
}

export interface MatrizPlanejamentoAnualOutput {
  ano: number
  total_planejado: number
  total_realizado: number
  percentual_execucao: number | string
  itens: LinhaPlanejamentoAnualOutput[]
}

export interface PlanejamentoAnualMetaBody {
  t1_planejado: number
  t2_planejado: number
  t3_planejado: number
  t4_planejado: number
  observacao?: string | null
}

export interface CronogramaVisitaOutput {
  id: number
  ano: number
  trimestre: number
  filial_id: number
  filial_nome: string
  auditor_lider_id: number | null
  auditor_lider_nome: string | null
  auditoria_id: number | null
  auditoria_codigo: string | null
  data_inicio_prevista: string
  data_fim_prevista: string
  dias_uteis_previstos: number
  data_inicio_realizada: string | null
  data_fim_realizada: string | null
  dias_uteis_realizados: number | null
  situacao: SituacaoCronograma
  observacao: string | null
  criado_por_id: number
  criado_em: string
  atualizado_em: string
}

export interface CronogramaVisitaCreateBody {
  filial_id: number
  auditor_lider_id?: number | null
  auditoria_id?: number | null
  data_inicio_prevista: string
  data_fim_prevista: string
  dias_uteis_previstos?: number | null
  observacao?: string | null
}

export interface CronogramaVisitaUpdateBody {
  auditor_lider_id?: number | null
  auditoria_id?: number | null
  data_inicio_prevista?: string | null
  data_fim_prevista?: string | null
  dias_uteis_previstos?: number | null
  data_inicio_realizada?: string | null
  data_fim_realizada?: string | null
  dias_uteis_realizados?: number | null
  situacao?: SituacaoCronograma | null
  observacao?: string | null
}