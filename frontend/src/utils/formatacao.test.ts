import { describe, expect, it } from 'vitest'
import { formatarData, formatarInteiro, formatarNota } from './formatacao'

describe('formatacao', () => {
  it('formata inteiros', () => expect(formatarInteiro(1234)).toBe('1.234'))
  it('formata data', () => expect(formatarData('2026-03-15')).toBe('15/03/2026'))
  it('formata nota com uma casa', () => expect(formatarNota('4.5')).toBe('4,5'))
})