import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useDebouncedValue } from './useDebouncedValue'

describe('useDebouncedValue', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('retorna o valor inicial imediatamente e só atualiza após o delay', () => {
    const { result, rerender } = renderHook(
      ({ value, delay }) => useDebouncedValue(value, delay),
      { initialProps: { value: 'inicial', delay: 300 } },
    )

    expect(result.current).toBe('inicial')

    rerender({ value: 'atualizado', delay: 300 })
    expect(result.current).toBe('inicial')

    act(() => {
      vi.advanceTimersByTime(299)
    })
    expect(result.current).toBe('inicial')

    act(() => {
      vi.advanceTimersByTime(1)
    })
    expect(result.current).toBe('atualizado')
  })

  it('cancela timers intermediários quando o valor muda antes do delay', () => {
    const { result, rerender } = renderHook(
      ({ value }) => useDebouncedValue(value, 300),
      { initialProps: { value: '' } },
    )

    rerender({ value: 'a' })
    act(() => {
      vi.advanceTimersByTime(150)
    })
    expect(result.current).toBe('')

    rerender({ value: 'ab' })
    act(() => {
      vi.advanceTimersByTime(150)
    })
    expect(result.current).toBe('')

    rerender({ value: 'abc' })
    act(() => {
      vi.advanceTimersByTime(299)
    })
    expect(result.current).toBe('')

    act(() => {
      vi.advanceTimersByTime(1)
    })
    expect(result.current).toBe('abc')
  })

  it('limpa o timer pendente ao desmontar', () => {
    const clearTimeoutSpy = vi.spyOn(globalThis, 'clearTimeout')
    const { rerender, unmount } = renderHook(
      ({ value }) => useDebouncedValue(value, 300),
      { initialProps: { value: 'um' } },
    )

    rerender({ value: 'dois' })
    unmount()

    expect(clearTimeoutSpy).toHaveBeenCalled()
    clearTimeoutSpy.mockRestore()
  })
})
