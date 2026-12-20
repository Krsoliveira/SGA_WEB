import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { CatalogoAtividadesPage } from './CatalogoAtividadesPage'

vi.mock('../../auth/useAuth', () => ({
  useAuth: () => ({
    token: 'token-teste',
    usuario: { id: 1, nome_completo: 'Admin Teste', role: 'ADMIN' },
    logout: vi.fn(),
  }),
}))

const listarCatalogoMock = vi.fn(async (_token: string, tipoId?: number) => ({
  items:
    tipoId === 1
      ? [
          {
            id: 10,
            uuid: '11111111-2222-3333-4444-555555555555',
            tipo_negocio_id: 1,
            titulo: 'Conferência de caixa',
            descricao: 'Verificar fundo fixo',
            peso: '1.0',
            ativa: true,
            versao: 2,
            objetivo: 'Validar integridade do caixa diário',
            teste_modelo: 'Conferir fechamento físico x ERP',
          },
        ]
      : [],
}))

const atualizarCatalogoMock = vi.fn(async (_token: string, id: number, body: unknown) => ({
  id,
  uuid: '11111111-2222-3333-4444-555555555555',
  tipo_negocio_id: 1,
  titulo: 'Conferência de caixa atualizada',
  descricao: 'Verificar fundo fixo',
  peso: '2.0',
  ativa: true,
  versao: 3,
  ...(body as object),
}))

const desativarCatalogoMock = vi.fn(async (_token: string, id: number) => ({
  id,
  uuid: '11111111-2222-3333-4444-555555555555',
  tipo_negocio_id: 1,
  titulo: 'Conferência de caixa',
  descricao: 'Verificar fundo fixo',
  peso: '1.0',
  ativa: false,
  versao: 2,
}))

const listarVersoesCatalogoMock = vi.fn(
  async (_token: string, catalogoId: number, page = 1, size = 20) => ({
    items: [
      {
        id: 101,
        catalogo_atividade_id: catalogoId,
        versao: 1,
        titulo: 'Conferência de caixa (original)',
        descricao: 'Verificar fundo fixo',
        objetivo: 'Objetivo inicial v1',
        risco: null,
        norma: null,
        sistema: null,
        passo_a_passo: null,
        teste_modelo: 'Teste modelo inicial v1',
        extensao_modelo: null,
        criterio_modelo: null,
        observacao_modelo: null,
        alterado_por_id: 1,
        alterado_em: '2026-03-10T14:00:00Z',
      },
    ],
    total: 1,
    page,
    size,
    total_pages: 1,
  }),
)

const baixarPtaPdfMock = vi.fn(
  async (_token: string, _catalogoId: number) =>
    new Blob(['%PDF-1.4 PTA001'], { type: 'application/pdf' }),
)

vi.mock('../../api/identidade', () => ({
  listarTiposNegocio: vi.fn(async () => ({
    items: [
      { id: 1, codigo: 'GERAL', nome: 'Geral', ativa: true },
      { id: 2, codigo: 'VAREJO', nome: 'Varejo', ativa: true },
    ],
  })),
  listarCatalogoAtividades: (token: string, tipoId?: number) =>
    listarCatalogoMock(token, tipoId),
  criarCatalogoAtividade: vi.fn(async () => ({
    id: 11,
    uuid: '99999999-8888-7777-6666-555555555555',
    tipo_negocio_id: 1,
    titulo: 'Nova atividade',
    descricao: null,
    peso: '1.0',
    ativa: true,
    versao: 1,
  })),
  atualizarCatalogoAtividade: (token: string, id: number, body: unknown) =>
    atualizarCatalogoMock(token, id, body),
  desativarCatalogoAtividade: (token: string, id: number) => desativarCatalogoMock(token, id),
  listarVersoesCatalogo: (token: string, catalogoId: number, page?: number, size?: number) =>
    listarVersoesCatalogoMock(token, catalogoId, page, size),
  baixarPtaPdf: (token: string, catalogoId: number) => baixarPtaPdfMock(token, catalogoId),
}))

describe('CatalogoAtividadesPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('CA-04: pré-seleciona GERAL e edita atividade do catálogo', async () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    })
    const user = userEvent.setup()

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <CatalogoAtividadesPage />
        </MemoryRouter>
      </QueryClientProvider>,
    )

    await waitFor(() => {
      expect(screen.getByText('Conferência de caixa')).toBeInTheDocument()
    })

    await user.click(screen.getByRole('button', { name: 'Editar Conferência de caixa' }))
    await user.click(screen.getByRole('button', { name: 'Salvar alterações' }))
    await waitFor(() => {
      expect(atualizarCatalogoMock).toHaveBeenCalled()
    })
  })

  it('CA-04: desativa atividade via diálogo de confirmação acessível (DELETE lógico)', async () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    })
    const user = userEvent.setup()

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <CatalogoAtividadesPage />
        </MemoryRouter>
      </QueryClientProvider>,
    )

    await waitFor(() => {
      expect(screen.getByText('Conferência de caixa')).toBeInTheDocument()
    })

    await user.click(screen.getByRole('button', { name: 'Desativar Conferência de caixa' }))
    await user.click(screen.getByRole('button', { name: 'Confirmar desativação' }))
    await waitFor(() => {
      expect(desativarCatalogoMock).toHaveBeenCalledWith('token-teste', 10)
    })
  })

  it('PR-3 PTA: edita teste_modelo na aba Textos-Modelo (Passo a passo), consulta histórico e baixa PDF PTA001', async () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    })
    const user = userEvent.setup()

    const originalCreateObjectURL = URL.createObjectURL
    const originalRevokeObjectURL = URL.revokeObjectURL
    const createObjectURLMock = vi.fn(() => 'blob:pta-001-teste')
    const revokeObjectURLMock = vi.fn()
    Object.defineProperty(URL, 'createObjectURL', {
      configurable: true,
      writable: true,
      value: createObjectURLMock,
    })
    Object.defineProperty(URL, 'revokeObjectURL', {
      configurable: true,
      writable: true,
      value: revokeObjectURLMock,
    })

    try {
      render(
        <QueryClientProvider client={queryClient}>
          <MemoryRouter>
            <CatalogoAtividadesPage />
          </MemoryRouter>
        </QueryClientProvider>,
      )

      await waitFor(() => {
        expect(screen.getByText('Conferência de caixa')).toBeInTheDocument()
      })
      expect(screen.getByText('v2')).toBeInTheDocument()

      await user.click(screen.getByRole('button', { name: 'Editar Conferência de caixa' }))
      const dialogEdicao = screen.getByRole('dialog', { name: /Editar atividade do catálogo/i })
      await user.click(within(dialogEdicao).getByRole('tab', { name: 'Textos-Modelo (Passo a passo)' }))

      const campoTesteModelo = within(dialogEdicao).getByLabelText('Testes realizados (modelo)')
      await user.clear(campoTesteModelo)
      await user.type(campoTesteModelo, 'Amostragem de 100% dos caixas da semana')
      await user.click(within(dialogEdicao).getByRole('button', { name: 'Salvar alterações' }))

      await waitFor(() => {
        expect(atualizarCatalogoMock).toHaveBeenCalledWith(
          'token-teste',
          10,
          expect.objectContaining({
            teste_modelo: 'Amostragem de 100% dos caixas da semana',
          }),
        )
        expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
      })

      await user.click(
        screen.getByRole('button', { name: 'Histórico de versões de Conferência de caixa' }),
      )
      const dialogHistorico = await screen.findByRole('dialog', {
        name: /Histórico de versões — Conferência de caixa/i,
      })
      await waitFor(() => {
        expect(listarVersoesCatalogoMock).toHaveBeenCalledWith('token-teste', 10, 1, 10)
        expect(within(dialogHistorico).getByText('v1')).toBeInTheDocument()
        expect(
          within(dialogHistorico).getByText('Conferência de caixa (original)'),
        ).toBeInTheDocument()
        expect(within(dialogHistorico).getByText(/Objetivo inicial v1/)).toBeInTheDocument()
        expect(within(dialogHistorico).getByText(/Teste modelo inicial v1/)).toBeInTheDocument()
      })
      await user.click(within(dialogHistorico).getByRole('button', { name: 'Fechar' }))
      await waitFor(() => {
        expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
      })

      await user.click(
        screen.getByRole('button', { name: 'Baixar PDF PTA001 de Conferência de caixa' }),
      )
      await waitFor(() => {
        expect(baixarPtaPdfMock).toHaveBeenCalledWith('token-teste', 10)
        expect(createObjectURLMock).toHaveBeenCalledTimes(1)
        expect(revokeObjectURLMock).toHaveBeenCalledWith('blob:pta-001-teste')
      })
    } finally {
      Object.defineProperty(URL, 'createObjectURL', {
        configurable: true,
        writable: true,
        value: originalCreateObjectURL,
      })
      Object.defineProperty(URL, 'revokeObjectURL', {
        configurable: true,
        writable: true,
        value: originalRevokeObjectURL,
      })
    }
  })
})
