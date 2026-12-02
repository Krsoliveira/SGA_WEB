import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { PendenciaOutput, RecuperacaoOutput } from '../types/api'
import { PendenciasRecuperacoesPage } from './PendenciasRecuperacoesPage'

vi.mock('../auth/useAuth', () => ({
  useAuth: () => ({
    token: 'token-teste',
    usuario: {
      id: 1,
      codigo: 'MGR01',
      nome_completo: 'Gestor SIAI',
      username: 'gestor',
      role: 'MANAGER',
      ativo: true,
      gerente_id: null,
      criado_em: '2026-01-01T00:00:00Z',
    },
    logout: vi.fn(),
  }),
}))

const pendenciaAberta: PendenciaOutput = {
  id: 11,
  filial_id: 10,
  filial_nome: 'Unidade Centro',
  auditoria_origem_id: 42,
  auditoria_origem_codigo: '2026.0042',
  atividade_origem_id: 101,
  auditoria_solucao_id: null,
  auditoria_solucao_codigo: null,
  descricao: 'Divergência de inventário no almoxarifado',
  evolucao: 'Aguardando recontagem física',
  situacao: 'ABERTA',
  reincidente: false,
  data_solucao: null,
  criado_por_id: 2,
  criado_por_nome: 'Marina Souza',
  criado_em: '2026-03-05T10:00:00Z',
  atualizado_em: '2026-03-05T10:00:00Z',
}

const recuperacoesMock: RecuperacaoOutput[] = [
  {
    id: 21,
    filial_id: 10,
    filial_nome: 'Unidade Centro',
    auditoria_id: 42,
    auditoria_codigo: '2026.0042',
    atividade_id: 101,
    valor: '1500.50',
    data_recuperacao: '2026-03-10',
    descricao: 'Estorno de cobrança indevida de fornecedor',
    registrado_por_id: 2,
    registrado_por_nome: 'Marina Souza',
    criado_em: '2026-03-10T12:00:00Z',
    atualizado_em: '2026-03-10T12:00:00Z',
  },
  {
    id: 22,
    filial_id: 10,
    filial_nome: 'Unidade Centro',
    auditoria_id: 42,
    auditoria_codigo: '2026.0042',
    atividade_id: null,
    valor: '499.50',
    data_recuperacao: '2026-03-12',
    descricao: 'Reembolso de duplicidade no fundo fixo',
    registrado_por_id: 2,
    registrado_por_nome: 'Marina Souza',
    criado_em: '2026-03-12T12:00:00Z',
    atualizado_em: '2026-03-12T12:00:00Z',
  },
]

const listarPendenciasMock = vi.fn(async () => ({
  items: [pendenciaAberta],
  total: 1,
  page: 1,
  size: 20,
  total_pages: 1,
}))

const atualizarPendenciaMock = vi.fn(async (_token: string, id: number, body: unknown) => ({
  ...pendenciaAberta,
  id,
  ...(body as object),
  situacao: 'SOLUCIONADA' as const,
  data_solucao: '2026-03-20',
}))

const listarRecuperacoesMock = vi.fn(async () => ({
  items: recuperacoesMock,
  total: 2,
  page: 1,
  size: 20,
  total_pages: 1,
}))

vi.mock('../api/gestaoSiai', () => ({
  listarPendencias: () => listarPendenciasMock(),
  atualizarPendencia: (token: string, id: number, body: unknown) =>
    atualizarPendenciaMock(token, id, body),
  listarRecuperacoes: () => listarRecuperacoesMock(),
}))

vi.mock('../api/cadastros', () => ({
  listarFiliaisAtivas: vi.fn(async () => ({
    items: [
      {
        id: 10,
        codigo: 10,
        nome: 'Unidade Centro',
        cidade: 'São Paulo',
        tipo_negocio_id: 1,
        ativa: true,
        criado_em: '2026-01-01T00:00:00Z',
      },
    ],
    total: 1,
    page: 1,
    size: 100,
    total_pages: 1,
  })),
}))

function renderPage() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={['/gestao/pendencias']}>
        <Routes>
          <Route path="/gestao/pendencias" element={<PendenciasRecuperacoesPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('PendenciasRecuperacoesPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('lista pendências, atualiza situação para SOLUCIONADA e exibe total em R$ na aba de Recuperação Financeira', async () => {
    const user = userEvent.setup()
    renderPage()

    // Listagem inicial de pendências
    expect(await screen.findByText('Divergência de inventário no almoxarifado')).toBeInTheDocument()
    expect(screen.getByText('2026.0042')).toBeInTheDocument()
    expect(screen.getByText('Aberta')).toBeInTheDocument()

    // Abrir diálogo de atualização e marcar como SOLUCIONADA
    await user.click(screen.getByRole('button', { name: /Atualizar/i }))
    const dialog = await screen.findByRole('dialog', { name: 'Atualizar pendência' })

    await user.click(within(dialog).getByLabelText('Situação da pendência'))
    await user.click(await screen.findByRole('option', { name: 'Solucionada' }))

    const campoEvolucao = within(dialog).getByLabelText('Evolução / providências')
    await user.clear(campoEvolucao)
    await user.type(campoEvolucao, 'Inventário ajustado e conferido pela gerência.')

    await user.click(within(dialog).getByRole('button', { name: 'Salvar atualização' }))

    await waitFor(() => {
      expect(atualizarPendenciaMock).toHaveBeenCalledWith(
        'token-teste',
        11,
        expect.objectContaining({
          situacao: 'SOLUCIONADA',
          evolucao: 'Inventário ajustado e conferido pela gerência.',
        }),
      )
    })

    // Trocar para aba de Recuperação Financeira
    await user.click(screen.getByRole('tab', { name: 'Recuperação Financeira' }))

    expect(
      await screen.findByText('Estorno de cobrança indevida de fornecedor'),
    ).toBeInTheDocument()
    expect(screen.getByText('Reembolso de duplicidade no fundo fixo')).toBeInTheDocument()
    expect(screen.getByText(/R\$\s*2\.000,00/)).toBeInTheDocument()
  })
})
