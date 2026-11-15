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

export interface AuditoriaResumo {
  id: number
  codigo_relatorio: string
  status: StatusAuditoria
  categoria_nome: string
  filial_nome: string
  realizado_por_nome: string
  data_inicio: string
}

export interface PaginaResponse<T> {
  items: T[]
  total: number
  page: number
  size: number
  total_pages: number
}