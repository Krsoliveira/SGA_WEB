import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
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
}))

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
  })),
  atualizarCatalogoAtividade: (token: string, id: number, body: unknown) =>
    atualizarCatalogoMock(token, id, body),
  desativarCatalogoAtividade: (token: string, id: number) => desativarCatalogoMock(token, id),
}))

describe('CatalogoAtividadesPage', () => {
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
})
