import { describe, expect, it } from 'vitest'
import { formatarData, formatarInteiro, formatarMoedaBrl, formatarNota } from './formatacao'

describe('formatacao', () => {
  it('formata inteiros', () => expect(formatarInteiro(1234)).toBe('1.234'))
  it('formata data', () => expect(formatarData('2026-03-15')).toBe('15/03/2026'))
  it('formata nota com uma casa', () => expect(formatarNota('4.5')).toBe('4,5'))
  it('formata moeda em BRL', () => {
    expect(formatarMoedaBrl(1234.5)).toMatch(/^R\$\s1\.234,50$/)
    expect(formatarMoedaBrl('9876.54')).toMatch(/^R\$\s9\.876,54$/)
  })
})