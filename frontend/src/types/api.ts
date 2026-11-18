export type Role = 'ADMIN' | 'MANAGER' | 'AUDITOR'

export type StatusAuditoria =
  | 'EM_ELABORACAO'
  | 'PENDENTE_REVISAO'
  | 'APROVADO'
  | 'CONCLUIDO'

export interface UsuarioOutput {
  id: number
  codigo: string
  nome_completo: string
  username: string
  role: Role
  ativo: boolean
  gerente_id: number | null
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

export interface DashboardResumo {
  total: number
  em_elaboracao: number
  pendente_revisao: number
  aprovado: number
  concluido: number
}

export interface FilialOutput {
  id: number
  nome: string
  cidade: string
  tipo_negocio_id: number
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
  criado_em: string
  atualizado_em: string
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
  nome: string
  ativa: boolean
  criado_em: string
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
}

export interface AuditoriaDetalhe extends AuditoriaResumo {
  ano_exercicio: number
  numero_sequencial: number
  aprovado_por_id: number | null
  notas_revisao: string | null
  contexto_apresentacao: string | null
  atualizado_em: string
  concluido_em: string | null
  atividades: { id: number; atividade_desc: string; situacao: string }[]
  anexos: { id: number; nome_original: string }[]
}

export interface AuditoriaCreateBody {
  categoria_id: number
  filial_id: number
  data_inicio: string
  realizado_por_id?: number
}

export interface PaginaResponse<T> {
  items: T[]
  total: number
  page: number
  size: number
  total_pages: number
}