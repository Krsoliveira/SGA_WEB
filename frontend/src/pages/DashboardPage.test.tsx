import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { AuditoriaResumo, DashboardResumo } from '../types/api'
import { DashboardPage } from './DashboardPage'

vi.mock('../auth/useAuth', () => ({
  useAuth: () => ({
    token: 'token-teste',
    usuario: {
      id: 1,
      codigo: 'MGR01',
      nome_completo: 'Gestor Teste',
      username: 'gestor',
      role: 'MANAGER',
      ativo: true,
      gerente_id: null,
      criado_em: '2026-01-01T00:00:00Z',
    },
    logout: vi.fn(),
  }),
}))

const resumoMock: DashboardResumo = {
  total: 10,
  em_elaboracao: 4,
  pendente_revisao: 2,
  aprovado: 3,
  concluido: 1,
  pendencias_abertas: 7,
  total_recuperado: '12500.00',
}

const auditoriasMock: AuditoriaResumo[] = [
  {
    id: 42,
    codigo_relatorio: '2026.0042',
    status: 'EM_ELABORACAO',
    categoria_id: 1,
    categoria_nome: 'Operacional',
    filial_id: 10,
    filial_nome: 'Unidade Centro',
    realizado_por_id: 2,
    realizado_por_nome: 'Marina Souza',
    data_inicio: '2026-03-01',
    data_final: null,
    criado_em: '2026-03-01T10:00:00Z',
    nota_final: '4.5',
  },
  {
    id: 43,
    codigo_relatorio: '2026.0043',
    status: 'PENDENTE_REVISAO',
    categoria_id: 1,
    categoria_nome: 'Operacional',
    filial_id: 10,
    filial_nome: 'Unidade Sul',
    realizado_por_id: 2,
    realizado_por_nome: 'Carlos Lima',
    data_inicio: '2026-03-05',
    data_final: null,
    criado_em: '2026-03-05T10:00:00Z',
    nota_final: '2.4',
  },
]

const fetchDashboardResumoMock = vi.fn(async () => resumoMock)
const listarAuditoriasMock = vi.fn(
  async (_token: string, filtros: { status?: string | null; busca?: string | null }) => {
    const filtrados = auditoriasMock.filter((item) => {
      if (filtros.status && item.status !== filtros.status) return false
      if (filtros.busca && !item.codigo_relatorio.includes(filtros.busca)) return false
      return true
    })
    return {
      items: filtrados,
      total: filtrados.length,
      page: 1,
      size: 20,
      total_pages: 1,
    }
  },
)

vi.mock('../api/auditorias', () => ({
  fetchDashboardResumo: () => fetchDashboardResumoMock(),
  listarAuditorias: (
    token: string,
    filtros: { status?: string | null; busca?: string | null },
  ) => listarAuditoriasMock(token, filtros),
  criarAuditoria: vi.fn(),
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
  listarCategoriasAtivas: vi.fn(async () => ({
    items: [
      {
        id: 1,
        nome: 'Operacional',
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
      <MemoryRouter initialEntries={['/']}>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/gestao/pendencias" element={<div>Tela de Pendências</div>} />
          <Route path="/auditorias/:id" element={<div>Detalhe Auditoria</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('DashboardPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('exibe KPIs, gráfico de distribuição por etapa, cards de gestão e tabela de auditorias', async () => {
    renderPage()

    expect(await screen.findByText('2026.0042')).toBeInTheDocument()
    expect(screen.getByText('2026.0043')).toBeInTheDocument()
    expect(screen.getByText('Distribuição por etapa da auditoria')).toBeInTheDocument()
    expect(screen.getByText('Pendências em aberto')).toBeInTheDocument()
    expect(screen.getByText('Total recuperado')).toBeInTheDocument()
    expect(screen.getByText(/R\$\s*12\.500,00/)).toBeInTheDocument()
    expect(screen.getByText('4,5')).toBeInTheDocument()
    expect(screen.getByText('2,4')).toBeInTheDocument()

    const cardGrafico = screen
      .getByText('Distribuição por etapa da auditoria')
      .closest('.MuiCard-root') as HTMLElement
    for (const rotulo of ['Em elaboração', 'Pendente de revisão', 'Aprovados', 'Concluídos']) {
      expect(within(cardGrafico).getByRole('button', { name: new RegExp(rotulo, 'i') })).toBeInTheDocument()
    }
  })

  it('filtra a tabela ao clicar na legenda do gráfico e limpa o filtro ao clicar novamente', async () => {
    const user = userEvent.setup()
    renderPage()

    expect(await screen.findByText('2026.0042')).toBeInTheDocument()

    const cardGrafico = screen
      .getByText('Distribuição por etapa da auditoria')
      .closest('.MuiCard-root') as HTMLElement
    const botaoPendente = within(cardGrafico).getByRole('button', {
      name: /Pendente de revisão/i,
    })

    await user.click(botaoPendente)

    await waitFor(() => {
      expect(listarAuditoriasMock).toHaveBeenLastCalledWith(
        'token-teste',
        expect.objectContaining({ status: 'PENDENTE_REVISAO' }),
      )
      expect(botaoPendente).toHaveAttribute('aria-pressed', 'true')
    })

    // Segundo clique limpa o filtro
    await user.click(botaoPendente)

    await waitFor(() => {
      expect(listarAuditoriasMock).toHaveBeenLastCalledWith(
        'token-teste',
        expect.objectContaining({ status: null }),
      )
      expect(botaoPendente).toHaveAttribute('aria-pressed', 'false')
    })
  })

  it('exibe estado vazio estruturado com botão Limpar filtros quando a busca não encontra registros', async () => {
    const user = userEvent.setup()
    renderPage()

    expect(await screen.findByText('2026.0042')).toBeInTheDocument()

    const campoBusca = screen.getByLabelText('Buscar relatório')
    await user.type(campoBusca, '9999.9999')
    await user.click(screen.getByRole('button', { name: 'Buscar' }))

    expect(
      await screen.findByText('Nenhuma auditoria encontrada com os filtros atuais'),
    ).toBeInTheDocument()

    const botoesLimpar = screen.getAllByRole('button', { name: /Limpar filtros/i })
    await user.click(botoesLimpar[botoesLimpar.length - 1])

    expect(await screen.findByText('2026.0042')).toBeInTheDocument()
  })
})
