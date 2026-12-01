import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { AuditoriaDetalhe, HistoricoVisitasAtividadeOutput } from '../types/api'
import { AuditoriaDetalhePage } from './AuditoriaDetalhePage'

vi.mock('../auth/useAuth', () => ({
  useAuth: () => ({
    token: 'token-teste',
    usuario: {
      id: 1,
      codigo: 'ADM01',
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

const auditoriaBase: AuditoriaDetalhe = {
  id: 42,
  codigo_relatorio: '2026.0042',
  ano_exercicio: 2026,
  numero_sequencial: 42,
  status: 'EM_ELABORACAO',
  categoria_id: 1,
  categoria_nome: 'Operacional',
  filial_id: 10,
  filial_nome: 'Unidade Centro',
  realizado_por_id: 2,
  realizado_por_nome: 'Auditor Responsável',
  aprovado_por_id: null,
  data_inicio: '2026-03-01',
  data_final: null,
  criado_em: '2026-03-01T10:00:00Z',
  atualizado_em: '2026-03-01T10:00:00Z',
  concluido_em: null,
  nota_final: null,
  notas_revisao: null,
  contexto_apresentacao: null,
  texto_introdutorio: 'Escopo focado nos controles internos do trimestre.',
  sugestoes_orientacoes: 'Reforçar conferência diária do fundo fixo.',
  equipe_participante: [
    {
      id: 2,
      codigo: 'AUD02',
      nome_completo: 'Marina Souza',
      cargo_funcional: 'Auditora Sênior',
    },
    {
      id: 3,
      codigo: 'AUD03',
      nome_completo: 'Carlos Lima',
      cargo_funcional: 'Auditor Pleno',
    },
  ],
  nota_calculo_detalhe: null,
  plano_acao: {
    exigido: false,
    descricao_acoes: null,
    prazo_alvo: null,
    responsavel: null,
  },
  atividades: [
    {
      id: 101,
      atividade_desc: 'Conferência de caixa',
      situacao: 'PENDENTE',
      catalogo_atividade_uuid: '11111111-2222-3333-4444-555555555555',
      nao_realizada_nesta_visita: false,
      testes_realizados: 'Contagem física do cofre e confronto com ERP',
      extensao_exames: '100% dos caixas',
      criterio_amostragem: 'Seleção integral dos turnos',
      periodo_abrangido: '1º Trimestre/2026',
      periodo_inicio: '2026-01-01',
      periodo_fim: '2026-03-31',
      horas_gastas: '4.5',
      observacao_resumo: 'Diferença de R$ 0,00 na contagem.',
      nao_conformidade: null,
      recomendacao: null,
    },
    {
      id: 102,
      atividade_desc: 'Verificação pontual avulsa',
      situacao: 'PENDENTE',
      catalogo_atividade_uuid: null,
      nao_realizada_nesta_visita: false,
      nao_conformidade: null,
      recomendacao: null,
    },
  ],
  anexos: [],
}

const historicoVisitasMockData: HistoricoVisitasAtividadeOutput = {
  atividade_id: 101,
  catalogo_atividade_uuid: '11111111-2222-3333-4444-555555555555',
  visitas: [
    {
      auditoria_id: 30,
      codigo_relatorio: '2025.0030',
      data_inicio: '2025-10-10',
      data_final: '2025-10-15',
      situacao: 'IRREGULARIDADE_LEVE',
      periodo_abrangido: '3º Trimestre/2025',
      horas_gastas: '3.0',
      testes_realizados: 'Contagem física de caixa da última visita',
      nao_conformidade: 'Falta de assinatura no fechamento diário.',
      recomendacao: 'Exigir dupla conferência.',
    },
    {
      auditoria_id: 12,
      codigo_relatorio: '2025.0012',
      data_inicio: '2025-04-05',
      data_final: '2025-04-09',
      situacao: 'SEM_IRREGULARIDADES',
      periodo_abrangido: '1º Trimestre/2025',
      horas_gastas: '2.5',
      testes_realizados: 'Confronto de boletim de caixa da penúltima visita',
      observacao_resumo: 'Sem desvios encontrados.',
    },
  ],
}

const obterAuditoriaMock = vi.fn(async () => auditoriaBase)
const atualizarAuditoriaMock = vi.fn(async (_token: string, _id: number, body: unknown) => ({
  ...auditoriaBase,
  ...(body as object),
}))
const atualizarAtividadeMock = vi.fn(
  async (_token: string, _auditoriaId: number, _atividadeId: number, _body: unknown) =>
    auditoriaBase,
)
const obterHistoricoVisitasAtividadeMock = vi.fn(async () => historicoVisitasMockData)

vi.mock('../api/auditorias', () => ({
  obterAuditoria: () => obterAuditoriaMock(),
  obterComparativoVisita: vi.fn(async () => ({
    auditoria_id: 42,
    filial_id: 10,
    auditoria_anterior_id: null,
    auditoria_anterior_codigo: null,
    itens: [],
  })),
  listarCatalogoNaoVinculadoAuditoria: vi.fn(async () => []),
  incluirAtividadeCatalogo: vi.fn(async () => auditoriaBase),
  atualizarAuditoria: (token: string, id: number, body: unknown) =>
    atualizarAuditoriaMock(token, id, body),
  atualizarAtividade: (token: string, auditoriaId: number, atividadeId: number, body: unknown) =>
    atualizarAtividadeMock(token, auditoriaId, atividadeId, body),
  criarAtividade: vi.fn(async () => auditoriaBase),
  atualizarPlanoAcao: vi.fn(async () => auditoriaBase),
  submeterAuditoria: vi.fn(async () => auditoriaBase),
  aprovarAuditoria: vi.fn(async () => auditoriaBase),
  rejeitarAuditoria: vi.fn(async () => auditoriaBase),
  concluirAuditoria: vi.fn(async () => auditoriaBase),
  obterHistoricoVisitasAtividade: () => obterHistoricoVisitasAtividadeMock(),
}))

vi.mock('../api/usuarios', () => ({
  listarUsuarios: vi.fn(async () => ({
    items: [
      {
        id: 2,
        codigo: 'AUD02',
        nome_completo: 'Marina Souza',
        username: 'marina',
        role: 'AUDITOR',
        ativo: true,
        gerente_id: 1,
        cargo_funcional: 'Auditora Sênior',
        criado_em: '2026-01-01T00:00:00Z',
      },
      {
        id: 3,
        codigo: 'AUD03',
        nome_completo: 'Carlos Lima',
        username: 'carlos',
        role: 'AUDITOR',
        ativo: true,
        gerente_id: 1,
        cargo_funcional: 'Auditor Pleno',
        criado_em: '2026-01-01T00:00:00Z',
      },
    ],
    total: 2,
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
      <MemoryRouter initialEntries={['/auditorias/42']}>
        <Routes>
          <Route path="/auditorias/:id" element={<AuditoriaDetalhePage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('AuditoriaDetalhePage — PR-4 (8 colunas SIAI, Capa/Equipe e Últimas Visitas)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('exibe seção Capa e Equipe Participante com chips e salva alterações via PATCH', async () => {
    const user = userEvent.setup()
    renderPage()

    await waitFor(() => {
      expect(screen.getByText('Relatório 2026.0042')).toBeInTheDocument()
    })

    expect(screen.getByText('Capa e Equipe Participante')).toBeInTheDocument()
    expect(screen.getByLabelText('Texto introdutório (capa do relatório)')).toHaveValue(
      'Escopo focado nos controles internos do trimestre.',
    )
    expect(screen.getByLabelText('Sugestões e orientações')).toHaveValue(
      'Reforçar conferência diária do fundo fixo.',
    )

    expect(screen.getByText('Marina Souza (Auditora Sênior)')).toBeInTheDocument()
    expect(screen.getByText('Carlos Lima (Auditor Pleno)')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Salvar capa e equipe' }))

    await waitFor(() => {
      expect(atualizarAuditoriaMock).toHaveBeenCalledWith(
        'token-teste',
        42,
        expect.objectContaining({
          texto_introdutorio: 'Escopo focado nos controles internos do trimestre.',
          sugestoes_orientacoes: 'Reforçar conferência diária do fundo fixo.',
          equipe_participante_ids: [2, 3],
        }),
      )
    })
  })

  it('renderiza todos os campos das 8 colunas SIAI na atividade e persiste via PATCH', async () => {
    const user = userEvent.setup()
    renderPage()

    await waitFor(() => {
      expect(screen.getByText('Conferência de caixa')).toBeInTheDocument()
    })

    const cardCaixa = screen.getByText('Conferência de caixa').closest('.MuiPaper-root')
    expect(cardCaixa).not.toBeNull()
    const escopo = within(cardCaixa as HTMLElement)

    expect(escopo.getByLabelText('Testes realizados')).toHaveValue(
      'Contagem física do cofre e confronto com ERP',
    )
    expect(escopo.getByLabelText('Extensão dos exames')).toHaveValue('100% dos caixas')
    expect(escopo.getByLabelText('Critério de amostragem')).toHaveValue(
      'Seleção integral dos turnos',
    )
    expect(escopo.getByLabelText('Período abrangido')).toHaveValue('1º Trimestre/2026')
    expect(escopo.getByLabelText('Período início')).toHaveValue('2026-01-01')
    expect(escopo.getByLabelText('Período fim')).toHaveValue('2026-03-31')
    expect(escopo.getByLabelText('Horas gastas')).toHaveValue(4.5)
    expect(escopo.getByLabelText('Situação')).toBeInTheDocument()
    expect(escopo.getByLabelText('Observação / Resumo')).toHaveValue(
      'Diferença de R$ 0,00 na contagem.',
    )
    expect(escopo.getByLabelText('Não conformidade')).toBeInTheDocument()
    expect(escopo.getByLabelText('Recomendação')).toBeInTheDocument()

    const campoPeriodo = escopo.getByLabelText('Período abrangido')
    await user.clear(campoPeriodo)
    await user.type(campoPeriodo, 'Jan a Mar/2026')
    await user.click(escopo.getByRole('button', { name: 'Salvar atividade' }))

    await waitFor(() => {
      expect(atualizarAtividadeMock).toHaveBeenCalledWith(
        'token-teste',
        42,
        101,
        expect.objectContaining({
          periodo_abrangido: 'Jan a Mar/2026',
          horas_gastas: 4.5,
          extensao_exames: '100% dos caixas',
          criterio_amostragem: 'Seleção integral dos turnos',
          periodo_inicio: '2026-01-01',
          periodo_fim: '2026-03-31',
        }),
      )
    })
  })

  it('abre diálogo Última e Penúltima Visitas apenas para atividades de catálogo e exibe dados da API', async () => {
    const user = userEvent.setup()
    renderPage()

    await waitFor(() => {
      expect(screen.getByText('Conferência de caixa')).toBeInTheDocument()
    })

    // Atividade sem catalogo_atividade_uuid não exibe o botão Últimas visitas
    const botoesHistorico = screen.getAllByRole('button', { name: /Últimas visitas/i })
    expect(botoesHistorico).toHaveLength(1)

    await user.click(botoesHistorico[0])

    const dialog = await screen.findByRole('dialog', {
      name: /Última e Penúltima Visitas — Conferência de caixa/i,
    })

    await waitFor(() => {
      expect(obterHistoricoVisitasAtividadeMock).toHaveBeenCalledTimes(1)
      expect(within(dialog).getByText(/^Última visita — Relatório/)).toBeInTheDocument()
      expect(within(dialog).getByText('2025.0030')).toBeInTheDocument()
      expect(
        within(dialog).getByText(/Contagem física de caixa da última visita/),
      ).toBeInTheDocument()
      expect(within(dialog).getByText(/^Penúltima visita — Relatório/)).toBeInTheDocument()
      expect(within(dialog).getByText('2025.0012')).toBeInTheDocument()
      expect(
        within(dialog).getByText(/Confronto de boletim de caixa da penúltima visita/),
      ).toBeInTheDocument()
    })

    await user.click(within(dialog).getByRole('button', { name: 'Fechar' }))
    await waitFor(() => {
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    })
  })
})
