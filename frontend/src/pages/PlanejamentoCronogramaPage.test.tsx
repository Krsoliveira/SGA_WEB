import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type {
  CronogramaVisitaOutput,
  MatrizPlanejamentoAnualOutput,
  Role,
} from '../types/api'
import { PlanejamentoCronogramaPage } from './PlanejamentoCronogramaPage'

let roleAtual: Role = 'MANAGER'

vi.mock('../auth/useAuth', () => ({
  useAuth: () => ({
    token: 'token-teste',
    usuario: {
      id: 1,
      codigo: 'MGR01',
      nome_completo: 'Gestor SIAI',
      username: 'gestor',
      role: roleAtual,
      ativo: true,
      gerente_id: null,
      criado_em: '2026-01-01T00:00:00Z',
    },
    logout: vi.fn(),
  }),
}))

const matrizMock: MatrizPlanejamentoAnualOutput = {
  ano: 2026,
  total_planejado: 8,
  total_realizado: 6,
  percentual_execucao: 75.0,
  itens: [
    {
      filial_id: 10,
      filial_codigo: 10,
      filial_nome: 'Unidade Centro',
      filial_uf: 'SP',
      ano: 2026,
      t1_planejado: 2,
      t2_planejado: 2,
      t3_planejado: 2,
      t4_planejado: 2,
      t1_realizado: 2,
      t2_realizado: 2,
      t3_realizado: 1,
      t4_realizado: 1,
      total_planejado: 8,
      total_realizado: 6,
      percentual_execucao: 75.0,
      observacao: 'Prioridade anual',
    },
  ],
}

const visitaMock: CronogramaVisitaOutput = {
  id: 31,
  ano: 2026,
  trimestre: 2,
  filial_id: 10,
  filial_nome: 'Unidade Centro',
  auditoria_id: null,
  auditoria_codigo: null,
  auditor_lider_id: 2,
  auditor_lider_nome: 'Marina Souza',
  data_inicio_prevista: '2026-04-06',
  data_fim_prevista: '2026-04-10',
  data_inicio_realizada: '2026-04-06',
  data_fim_realizada: '2026-04-09',
  dias_uteis_previstos: 5,
  dias_uteis_realizados: 4,
  situacao: 'REALIZADA',
  observacao: 'Visita regular T2',
  criado_por_id: 1,
  criado_em: '2026-03-01T10:00:00Z',
  atualizado_em: '2026-04-09T18:00:00Z',
}

const obterMatrizMock = vi.fn(async () => matrizMock)
const salvarMetaMock = vi.fn(async (_token: string, _ano: number, _filialId: number, body: unknown) => ({
  ...matrizMock.itens[0],
  ...(body as object),
}))
const listarCronogramaMock = vi.fn(async () => ({
  items: [visitaMock],
  total: 1,
  page: 1,
  size: 20,
  total_pages: 1,
}))
const criarVisitaMock = vi.fn(async (_token: string, body: unknown) => ({
  ...visitaMock,
  id: 32,
  ...(body as object),
  situacao: 'PLANEJADA' as const,
}))
const atualizarVisitaMock = vi.fn(async (_token: string, id: number, body: unknown) => ({
  ...visitaMock,
  id,
  ...(body as object),
}))
const removerVisitaMock = vi.fn(async (_token: string, _visitaId: number) => undefined)

vi.mock('../api/planejamento', () => ({
  obterMatrizPlanejamentoAnual: () => obterMatrizMock(),
  salvarMetaPlanejamentoAnual: (token: string, ano: number, filialId: number, body: unknown) =>
    salvarMetaMock(token, ano, filialId, body),
  listarCronograma: () => listarCronogramaMock(),
  criarVisitaCronograma: (token: string, body: unknown) => criarVisitaMock(token, body),
  atualizarVisitaCronograma: (token: string, visitaId: number, body: unknown) =>
    atualizarVisitaMock(token, visitaId, body),
  removerVisitaCronograma: (token: string, visitaId: number) => removerVisitaMock(token, visitaId),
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

vi.mock('../api/usuarios', () => ({
  listarUsuarios: vi.fn(async () => ({
    items: [
      {
        id: 2,
        codigo: 'AUD01',
        nome_completo: 'Marina Souza',
        username: 'marina',
        role: 'AUDITOR',
        ativo: true,
        gerente_id: 1,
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
      <MemoryRouter initialEntries={['/gestao/planejamento']}>
        <Routes>
          <Route path="/gestao/planejamento" element={<PlanejamentoCronogramaPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('PlanejamentoCronogramaPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    roleAtual = 'MANAGER'
  })

  it('renderiza a matriz trimestral, salva metas editadas, alterna para Cronograma de Visitas e agenda nova visita', async () => {
    const user = userEvent.setup()
    renderPage()

    // Matriz Trimestral — cards e linha
    expect(await screen.findByText('Unidade Centro')).toBeInTheDocument()
    expect(screen.getByText('Total Planejado')).toBeInTheDocument()
    expect(screen.getByText('Total Realizado')).toBeInTheDocument()
    expect(screen.getByText('6 / 8')).toBeInTheDocument()
    expect(screen.getAllByText('75,0%').length).toBeGreaterThanOrEqual(1)

    // Editar metas pelo gestor
    await user.click(screen.getByRole('button', { name: /Editar metas/i }))
    const dialogMetas = await screen.findByRole('dialog', { name: /Editar metas/i })

    const campoT1 = within(dialogMetas).getByLabelText('T1 planejado')
    await user.clear(campoT1)
    await user.type(campoT1, '3')

    const campoObs = within(dialogMetas).getByLabelText('Observação')
    await user.clear(campoObs)
    await user.type(campoObs, 'Meta revisada no Q1')

    await user.click(within(dialogMetas).getByRole('button', { name: 'Salvar metas' }))

    await waitFor(() => {
      expect(salvarMetaMock).toHaveBeenCalledWith(
        'token-teste',
        2026,
        10,
        expect.objectContaining({
          t1_planejado: 3,
          t2_planejado: 2,
          t3_planejado: 2,
          t4_planejado: 2,
          observacao: 'Meta revisada no Q1',
        }),
      )
    })

    // Trocar para aba Cronograma de Visitas
    await user.click(screen.getByRole('tab', { name: 'Cronograma de Visitas' }))

    expect(await screen.findByText('Visita regular T2')).toBeInTheDocument()
    expect(screen.getByText('5 prev.')).toBeInTheDocument()
    expect(screen.getByText('4 real.')).toBeInTheDocument()
    expect(screen.getByText('Realizada')).toBeInTheDocument()

    // Agendar nova visita
    await user.click(screen.getByRole('button', { name: /Agendar visita/i }))
    const dialogAgendar = await screen.findByRole('dialog', { name: 'Agendar visita' })

    await user.click(within(dialogAgendar).getByLabelText(/Filial/i))
    await user.click(await screen.findByRole('option', { name: 'Unidade Centro' }))

    await user.type(within(dialogAgendar).getByLabelText(/Data prevista início/i), '2026-07-06')
    await user.type(within(dialogAgendar).getByLabelText(/Data prevista fim/i), '2026-07-10')

    await user.click(within(dialogAgendar).getByLabelText(/Auditor líder/i))
    await user.click(await screen.findByRole('option', { name: 'Marina Souza' }))

    await user.type(within(dialogAgendar).getByLabelText('Observação'), 'Auditoria programada T3')

    await user.click(within(dialogAgendar).getByRole('button', { name: 'Agendar visita' }))

    await waitFor(() => {
      expect(criarVisitaMock).toHaveBeenCalledWith(
        'token-teste',
        expect.objectContaining({
          filial_id: 10,
          data_inicio_prevista: '2026-07-06',
          data_fim_prevista: '2026-07-10',
          auditor_lider_id: 2,
          observacao: 'Auditoria programada T3',
        }),
      )
    })
  })

  it('oculta ações de escrita quando o usuário autenticado é AUDITOR', async () => {
    roleAtual = 'AUDITOR'
    const user = userEvent.setup()
    renderPage()

    expect(await screen.findByText('Unidade Centro')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Editar metas/i })).not.toBeInTheDocument()

    await user.click(screen.getByRole('tab', { name: 'Cronograma de Visitas' }))
    expect(await screen.findByText('Visita regular T2')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Agendar visita/i })).not.toBeInTheDocument()
  })
})
