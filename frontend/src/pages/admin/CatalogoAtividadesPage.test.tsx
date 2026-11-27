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
}))

describe('CatalogoAtividadesPage', () => {
  it('pré-seleciona GERAL e mantém o tipo do formulário independente ao limpar o filtro da tabela', async () => {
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

    const filtroSelect = screen.getByLabelText('Filtrar listagem')
    await user.click(filtroSelect)
    await user.click(screen.getByRole('option', { name: 'Todos os tipos' }))

    const inputTitulo = screen.getByLabelText(/Título da atividade/i)
    await user.type(inputTitulo, 'Auditoria de cofre')

    const botaoCadastrar = screen.getByRole('button', { name: 'Cadastrar atividade' })
    expect(botaoCadastrar).toBeEnabled()
  })
})
