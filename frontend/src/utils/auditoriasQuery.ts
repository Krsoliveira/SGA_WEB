import type { StatusAuditoria } from '../types/api'

export const TAMANHO_PAGINA_AUDITORIAS = 20

export type FiltrosListaAuditorias = {
  page: number
  size?: number
  status?: StatusAuditoria | null
  filial_id?: number | null
  categoria_id?: number | null
  busca?: string | null
}

export function montarQueryListaAuditorias(filtros: FiltrosListaAuditorias): URLSearchParams {
  const q = new URLSearchParams({
    page: String(filtros.page),
    size: String(filtros.size ?? TAMANHO_PAGINA_AUDITORIAS),
  })
  if (filtros.status) q.set('status', filtros.status)
  if (filtros.filial_id) q.set('filial_id', String(filtros.filial_id))
  if (filtros.categoria_id) q.set('categoria_id', String(filtros.categoria_id))
  const busca = filtros.busca?.trim()
  if (busca) q.set('busca', busca)
  return q
}