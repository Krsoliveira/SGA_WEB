import { describe, expect, it } from 'vitest'
import { montarQueryListaAuditorias } from './auditoriasQuery'

describe('montarQueryListaAuditorias', () => {
  it('inclui paginação padrão', () => {
    const q = montarQueryListaAuditorias({ page: 2 })
    expect(q.get('page')).toBe('2')
    expect(q.get('size')).toBe('20')
  })

  it('aplica filtros opcionais e ignora busca vazia', () => {
    const q = montarQueryListaAuditorias({
      page: 1,
      status: 'APROVADO',
      filial_id: 3,
      categoria_id: 7,
      busca: '  2026.001  ',
    })
    expect(q.get('status')).toBe('APROVADO')
    expect(q.get('filial_id')).toBe('3')
    expect(q.get('categoria_id')).toBe('7')
    expect(q.get('busca')).toBe('2026.001')
  })

  it('omite status quando não definido', () => {
    const q = montarQueryListaAuditorias({ page: 1, busca: '   ' })
    expect(q.has('status')).toBe(false)
    expect(q.has('busca')).toBe(false)
  })
})