import ContentCopyIcon from '@mui/icons-material/ContentCopy'
import HistoryOutlinedIcon from '@mui/icons-material/HistoryOutlined'
import PictureAsPdfOutlinedIcon from '@mui/icons-material/PictureAsPdfOutlined'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import CircularProgress from '@mui/material/CircularProgress'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Divider from '@mui/material/Divider'
import IconButton from '@mui/material/IconButton'
import Link from '@mui/material/Link'
import MenuItem from '@mui/material/MenuItem'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Tab from '@mui/material/Tab'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import Tabs from '@mui/material/Tabs'
import TextField from '@mui/material/TextField'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { ApiError } from '../../api/client'
import {
  atualizarCatalogoAtividade,
  baixarPtaPdf,
  type CatalogoPtaCamposBody,
  criarCatalogoAtividade,
  desativarCatalogoAtividade,
  listarCatalogoAtividades,
  listarTiposNegocio,
  listarVersoesCatalogo,
} from '../../api/identidade'
import { useAuth } from '../../auth/useAuth'
import { useDebouncedValue } from '../../hooks/useDebouncedValue'
import type { CatalogoAtividadePadraoOutput, TipoNegocioOutput } from '../../types/api'
import { formatarData } from '../../utils/formatacao'

type FiltroStatusCatalogo = 'TODAS' | 'ATIVAS' | 'INATIVAS'

interface PtaFormState {
  titulo: string
  descricao: string
  peso: string
  objetivo: string
  risco: string
  norma: string
  sistema: string
  passo_a_passo: string
  teste_modelo: string
  extensao_modelo: string
  criterio_modelo: string
  observacao_modelo: string
}

const PTA_FORM_INICIAL: PtaFormState = {
  titulo: '',
  descricao: '',
  peso: '1.0',
  objetivo: '',
  risco: '',
  norma: '',
  sistema: '',
  passo_a_passo: '',
  teste_modelo: '',
  extensao_modelo: '',
  criterio_modelo: '',
  observacao_modelo: '',
}

function ptaFormDeItem(item: CatalogoAtividadePadraoOutput): PtaFormState {
  return {
    titulo: item.titulo,
    descricao: item.descricao ?? '',
    peso: String(item.peso),
    objetivo: item.objetivo ?? '',
    risco: item.risco ?? '',
    norma: item.norma ?? '',
    sistema: item.sistema ?? '',
    passo_a_passo: item.passo_a_passo ?? '',
    teste_modelo: item.teste_modelo ?? '',
    extensao_modelo: item.extensao_modelo ?? '',
    criterio_modelo: item.criterio_modelo ?? '',
    observacao_modelo: item.observacao_modelo ?? '',
  }
}

function montarCamposPtaParaCriacao(form: PtaFormState): CatalogoPtaCamposBody {
  const opt = (v: string) => v.trim() || undefined
  return {
    objetivo: opt(form.objetivo),
    risco: opt(form.risco),
    norma: opt(form.norma),
    sistema: opt(form.sistema),
    passo_a_passo: opt(form.passo_a_passo),
    teste_modelo: opt(form.teste_modelo),
    extensao_modelo: opt(form.extensao_modelo),
    criterio_modelo: opt(form.criterio_modelo),
    observacao_modelo: opt(form.observacao_modelo),
  }
}

function montarCamposPtaParaEdicao(form: PtaFormState): CatalogoPtaCamposBody {
  const optNull = (v: string) => v.trim() || null
  return {
    objetivo: optNull(form.objetivo),
    risco: optNull(form.risco),
    norma: optNull(form.norma),
    sistema: optNull(form.sistema),
    passo_a_passo: optNull(form.passo_a_passo),
    teste_modelo: optNull(form.teste_modelo),
    extensao_modelo: optNull(form.extensao_modelo),
    criterio_modelo: optNull(form.criterio_modelo),
    observacao_modelo: optNull(form.observacao_modelo),
  }
}

interface CamposPtaAbasProps {
  idPrefixo: string
  abaAtiva: number
  onMudarAba: (novaAba: number) => void
  form: PtaFormState
  onAlterarCampo: <K extends keyof PtaFormState>(campo: K, valor: PtaFormState[K]) => void
  tipoNegocio?: {
    valor: number | ''
    opcoes: TipoNegocioOutput[]
    onChange: (novoId: number | '') => void
  }
}

function CamposPtaAbas({
  idPrefixo,
  abaAtiva,
  onMudarAba,
  form,
  onAlterarCampo,
  tipoNegocio,
}: CamposPtaAbasProps) {
  return (
    <Box>
      <Tabs
        value={abaAtiva}
        onChange={(_event, value: number) => onMudarAba(value)}
        aria-label="Seções do formulário PTA"
        sx={{ borderBottom: 1, borderColor: 'divider', mb: 2 }}
      >
        <Tab
          id={`${idPrefixo}-tab-0`}
          aria-controls={`${idPrefixo}-panel-0`}
          label="Dados Gerais & Normativos"
        />
        <Tab
          id={`${idPrefixo}-tab-1`}
          aria-controls={`${idPrefixo}-panel-1`}
          label="Textos-Modelo (Passo a passo)"
        />
      </Tabs>

      {abaAtiva === 0 && (
        <Box
          role="tabpanel"
          id={`${idPrefixo}-panel-0`}
          aria-labelledby={`${idPrefixo}-tab-0`}
          sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}
        >
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: {
                xs: '1fr',
                md: tipoNegocio ? '220px minmax(220px, 1fr) 120px' : 'minmax(220px, 1fr) 120px',
              },
              gap: 2,
            }}
          >
            {tipoNegocio && (
              <TextField
                select
                label="Tipo de negócio"
                size="small"
                fullWidth
                value={tipoNegocio.valor}
                onChange={(e) =>
                  tipoNegocio.onChange(e.target.value === '' ? '' : Number(e.target.value))
                }
              >
                <MenuItem value="">Selecione…</MenuItem>
                {tipoNegocio.opcoes.map((t) => (
                  <MenuItem key={t.id} value={t.id}>
                    {t.codigo} — {t.nome}
                  </MenuItem>
                ))}
              </TextField>
            )}

            <TextField
              label="Título da atividade"
              value={form.titulo}
              onChange={(e) => onAlterarCampo('titulo', e.target.value)}
              size="small"
              fullWidth
              required
            />

            <TextField
              label="Peso"
              type="number"
              value={form.peso}
              onChange={(e) => onAlterarCampo('peso', e.target.value)}
              size="small"
              fullWidth
              slotProps={{ htmlInput: { min: '0.001', max: '999.999', step: '0.1' } }}
            />
          </Box>

          <TextField
            label="Procedimento / descrição (opcional)"
            value={form.descricao}
            onChange={(e) => onAlterarCampo('descricao', e.target.value)}
            size="small"
            fullWidth
            multiline
            minRows={2}
          />

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' },
              gap: 2,
            }}
          >
            <TextField
              label="Objetivo"
              value={form.objetivo}
              onChange={(e) => onAlterarCampo('objetivo', e.target.value)}
              size="small"
              fullWidth
              multiline
              minRows={2}
            />
            <TextField
              label="Risco"
              value={form.risco}
              onChange={(e) => onAlterarCampo('risco', e.target.value)}
              size="small"
              fullWidth
              multiline
              minRows={2}
            />
          </Box>

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' },
              gap: 2,
            }}
          >
            <TextField
              label="Norma"
              value={form.norma}
              onChange={(e) => onAlterarCampo('norma', e.target.value)}
              size="small"
              fullWidth
            />
            <TextField
              label="Sistema"
              value={form.sistema}
              onChange={(e) => onAlterarCampo('sistema', e.target.value)}
              size="small"
              fullWidth
            />
          </Box>

          <TextField
            label="Passo a passo"
            value={form.passo_a_passo}
            onChange={(e) => onAlterarCampo('passo_a_passo', e.target.value)}
            size="small"
            fullWidth
            multiline
            minRows={3}
          />
        </Box>
      )}

      {abaAtiva === 1 && (
        <Box
          role="tabpanel"
          id={`${idPrefixo}-panel-1`}
          aria-labelledby={`${idPrefixo}-tab-1`}
          sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}
        >
          <TextField
            label="Testes realizados (modelo)"
            value={form.teste_modelo}
            onChange={(e) => onAlterarCampo('teste_modelo', e.target.value)}
            size="small"
            fullWidth
            multiline
            minRows={2}
          />
          <TextField
            label="Extensão dos exames (modelo)"
            value={form.extensao_modelo}
            onChange={(e) => onAlterarCampo('extensao_modelo', e.target.value)}
            size="small"
            fullWidth
            multiline
            minRows={2}
          />
          <TextField
            label="Critério de amostragem (modelo)"
            value={form.criterio_modelo}
            onChange={(e) => onAlterarCampo('criterio_modelo', e.target.value)}
            size="small"
            fullWidth
            multiline
            minRows={2}
          />
          <TextField
            label="Observação / Resumo (modelo)"
            value={form.observacao_modelo}
            onChange={(e) => onAlterarCampo('observacao_modelo', e.target.value)}
            size="small"
            fullWidth
            multiline
            minRows={2}
          />
        </Box>
      )}
    </Box>
  )
}

export function CatalogoAtividadesPage() {
  const { token } = useAuth()
  const queryClient = useQueryClient()
  const [tipoCadastroEscolha, setTipoCadastroEscolha] = useState<number | '' | undefined>(
    undefined,
  )
  const [filtroTipoEscolha, setFiltroTipoEscolha] = useState<number | '' | undefined>(undefined)
  const [filtroStatus, setFiltroStatus] = useState<FiltroStatusCatalogo>('TODAS')
  const [busca, setBusca] = useState('')
  const buscaDebounced = useDebouncedValue(busca, 300)

  const [abaCriar, setAbaCriar] = useState(0)
  const [formCriar, setFormCriar] = useState<PtaFormState>(PTA_FORM_INICIAL)

  const [editando, setEditando] = useState<CatalogoAtividadePadraoOutput | null>(null)
  const [abaEditar, setAbaEditar] = useState(0)
  const [formEditar, setFormEditar] = useState<PtaFormState>(PTA_FORM_INICIAL)

  const [desativando, setDesativando] = useState<CatalogoAtividadePadraoOutput | null>(null)

  const [historicoItem, setHistoricoItem] = useState<CatalogoAtividadePadraoOutput | null>(null)
  const [historicoPage, setHistoricoPage] = useState(1)

  const [baixandoPdfId, setBaixandoPdfId] = useState<number | null>(null)
  const [erroPdf, setErroPdf] = useState<string | null>(null)

  const tiposQuery = useQuery({
    queryKey: ['tipos-negocio'],
    enabled: Boolean(token),
    queryFn: () => listarTiposNegocio(token!),
    staleTime: 5 * 60_000,
  })

  const tipoGeralId = useMemo(() => {
    const geral = tiposQuery.data?.items.find((t) => t.codigo === 'GERAL')
    return geral?.id
  }, [tiposQuery.data])

  const tipoCadastroId: number | '' =
    tipoCadastroEscolha !== undefined ? tipoCadastroEscolha : (tipoGeralId ?? '')
  const filtroTipoId: number | '' =
    filtroTipoEscolha !== undefined ? filtroTipoEscolha : (tipoGeralId ?? '')

  const filtroAtivaParam =
    filtroStatus === 'ATIVAS' ? true : filtroStatus === 'INATIVAS' ? false : null

  const catalogoQuery = useQuery({
    queryKey: ['catalogo-atividades', filtroTipoId, filtroStatus, buscaDebounced],
    enabled: Boolean(token),
    queryFn: () =>
      listarCatalogoAtividades(token!, filtroTipoId === '' ? undefined : filtroTipoId, {
        busca: buscaDebounced.trim() || undefined,
        ativa: filtroAtivaParam,
      }),
  })

  const historicoQuery = useQuery({
    queryKey: ['catalogo-versoes', historicoItem?.id, historicoPage],
    enabled: Boolean(token && historicoItem),
    queryFn: () => listarVersoesCatalogo(token!, historicoItem!.id, historicoPage, 10),
  })

  const criarMutation = useMutation({
    mutationFn: () =>
      criarCatalogoAtividade(token!, {
        tipo_negocio_id: Number(tipoCadastroId),
        titulo: formCriar.titulo.trim(),
        descricao: formCriar.descricao.trim() || undefined,
        peso: formCriar.peso.trim() || '1.0',
        ...montarCamposPtaParaCriacao(formCriar),
      }),
    onSuccess: () => {
      setFormCriar(PTA_FORM_INICIAL)
      setAbaCriar(0)
      void queryClient.invalidateQueries({ queryKey: ['catalogo-atividades'] })
    },
  })

  const editarMutation = useMutation({
    mutationFn: (params: {
      id: number
      body: CatalogoPtaCamposBody & {
        titulo?: string
        descricao?: string | null
        peso?: string
        ativa?: boolean
      }
    }) => atualizarCatalogoAtividade(token!, params.id, params.body),
    onSuccess: () => {
      setEditando(null)
      void queryClient.invalidateQueries({ queryKey: ['catalogo-atividades'] })
      void queryClient.invalidateQueries({ queryKey: ['catalogo-versoes'] })
    },
  })

  const desativarMutation = useMutation({
    mutationFn: (id: number) => desativarCatalogoAtividade(token!, id),
    onSuccess: () => {
      setDesativando(null)
      void queryClient.invalidateQueries({ queryKey: ['catalogo-atividades'] })
    },
  })

  const abrirDialogEdicao = (item: CatalogoAtividadePadraoOutput) => {
    setEditando(item)
    setAbaEditar(0)
    setFormEditar(ptaFormDeItem(item))
  }

  const abrirDialogHistorico = (item: CatalogoAtividadePadraoOutput) => {
    setHistoricoItem(item)
    setHistoricoPage(1)
  }

  const handleBaixarPtaPdf = async (item: CatalogoAtividadePadraoOutput) => {
    if (!token || baixandoPdfId !== null) return
    setErroPdf(null)
    setBaixandoPdfId(item.id)
    let objectUrl: string | null = null
    try {
      const blob = await baixarPtaPdf(token, item.id)
      objectUrl = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = objectUrl
      link.download = `PTA-${item.id}-v${item.versao ?? 1}.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()
    } catch (err) {
      setErroPdf(
        err instanceof ApiError
          ? err.message
          : 'Não foi possível baixar o PDF PTA001 da atividade.',
      )
    } finally {
      if (objectUrl) {
        URL.revokeObjectURL(objectUrl)
      }
      setBaixandoPdfId(null)
    }
  }

  const erroCriar =
    criarMutation.error instanceof ApiError
      ? criarMutation.error.message
      : criarMutation.error
        ? 'Não foi possível incluir a atividade no catálogo.'
        : null

  const erroEditar =
    editarMutation.error instanceof ApiError
      ? editarMutation.error.message
      : editarMutation.error
        ? 'Não foi possível atualizar a atividade.'
        : null

  const erroDesativar =
    desativarMutation.error instanceof ApiError
      ? desativarMutation.error.message
      : desativarMutation.error
        ? 'Não foi possível desativar a atividade.'
        : null

  const erroHistorico =
    historicoQuery.error instanceof ApiError
      ? historicoQuery.error.message
      : historicoQuery.error
        ? 'Não foi possível carregar o histórico de versões.'
        : null

  const tipoSelecionado = tiposQuery.data?.items.find((t) => t.id === tipoCadastroId)
  const itensCatalogo = catalogoQuery.data?.items ?? []
  const versoesHistorico = historicoQuery.data?.items ?? []
  const totalPaginasHistorico = historicoQuery.data?.total_pages ?? 1

  return (
    <>
      <Typography variant="h5" component="h1" sx={{ mb: 0.75, fontWeight: 700 }}>
        Atividades padrão (catálogo PTA)
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3, maxWidth: '85ch' }}>
        Cadastre aqui os Programas de Trabalho de Auditoria reutilizáveis com seus textos-modelo e
        passo a passo. Cada item pertence a um <strong>tipo de negócio</strong> — use{' '}
        <strong>GERAL</strong> para atividades comuns a todas as unidades. Depois, vincule o pacote
        em{' '}
        <Link component={RouterLink} to="/admin/filiais">
          Unidades (filiais)
        </Link>
        . O UUID permanece estável para comparativo entre visitas.
      </Typography>

      <Paper sx={{ p: 2.5, mb: 3 }}>
        <Box
          sx={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'baseline',
            justifyContent: 'space-between',
            gap: 1,
            mb: 1.5,
          }}
        >
          <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
            Nova atividade PTA no catálogo
          </Typography>
          <Typography variant="caption" color="text.secondary">
            {tipoSelecionado?.codigo === 'GERAL'
              ? 'Catálogo GERAL selecionado — disponível para todas as unidades.'
              : tipoSelecionado
                ? `Tipo ${tipoSelecionado.codigo} — disponível para filiais deste segmento.`
                : 'Selecione o tipo de negócio para habilitar o cadastro.'}
          </Typography>
        </Box>

        <Box
          component="form"
          onSubmit={(e) => {
            e.preventDefault()
            if (tipoCadastroId !== '' && formCriar.titulo.trim() && !criarMutation.isPending) {
              criarMutation.mutate()
            }
          }}
        >
          <CamposPtaAbas
            idPrefixo="criar-pta"
            abaAtiva={abaCriar}
            onMudarAba={setAbaCriar}
            form={formCriar}
            onAlterarCampo={(campo, valor) =>
              setFormCriar((prev) => ({ ...prev, [campo]: valor }))
            }
            tipoNegocio={{
              valor: tipoCadastroId,
              opcoes: tiposQuery.data?.items ?? [],
              onChange: (novoId) => {
                setTipoCadastroEscolha(novoId)
                if (novoId !== '') setFiltroTipoEscolha(novoId)
              },
            }}
          />

          <Box sx={{ display: 'flex', justifyContent: 'flex-end', mt: 2 }}>
            <Button
              type="submit"
              variant="contained"
              disabled={
                tipoCadastroId === '' || !formCriar.titulo.trim() || criarMutation.isPending
              }
            >
              {criarMutation.isPending ? 'Salvando…' : 'Cadastrar atividade'}
            </Button>
          </Box>
        </Box>

        {erroCriar && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {erroCriar}
          </Alert>
        )}
      </Paper>

      {erroPdf && (
        <Alert severity="error" onClose={() => setErroPdf(null)} sx={{ mb: 2 }}>
          {erroPdf}
        </Alert>
      )}

      <Paper sx={{ overflow: 'hidden' }}>
        <Box
          sx={{
            p: 2,
            display: 'flex',
            flexWrap: 'wrap',
            gap: 2,
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, alignItems: 'center', flex: 1 }}>
            <TextField
              select
              label="Filtrar listagem"
              size="small"
              sx={{ minWidth: 220 }}
              value={filtroTipoId}
              onChange={(e) =>
                setFiltroTipoEscolha(e.target.value === '' ? '' : Number(e.target.value))
              }
            >
              <MenuItem value="">Todos os tipos</MenuItem>
              {tiposQuery.data?.items.map((t) => (
                <MenuItem key={t.id} value={t.id}>
                  {t.codigo} — {t.nome}
                </MenuItem>
              ))}
            </TextField>

            <TextField
              select
              label="Status"
              size="small"
              sx={{ minWidth: 150 }}
              value={filtroStatus}
              onChange={(e) => setFiltroStatus(e.target.value as FiltroStatusCatalogo)}
            >
              <MenuItem value="TODAS">Todas</MenuItem>
              <MenuItem value="ATIVAS">Ativas</MenuItem>
              <MenuItem value="INATIVAS">Inativas</MenuItem>
            </TextField>

            <TextField
              label="Buscar por título"
              size="small"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              sx={{ minWidth: 220, flex: { xs: '1 1 100%', sm: '0 1 280px' } }}
            />
          </Box>

          <Typography
            variant="caption"
            color="text.secondary"
            sx={{ fontVariantNumeric: 'tabular-nums' }}
          >
            {catalogoQuery.data
              ? `${itensCatalogo.length} ${itensCatalogo.length === 1 ? 'atividade cadastrada' : 'atividades cadastradas'}`
              : ''}
          </Typography>
        </Box>

        <Divider />

        {catalogoQuery.isLoading ? (
          <Box sx={{ p: 4, display: 'flex', justifyContent: 'center' }}>
            <CircularProgress size={28} />
          </Box>
        ) : (
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell sx={{ width: 100 }}>Tipo</TableCell>
                  <TableCell sx={{ width: 310 }}>Identificador (UUID)</TableCell>
                  <TableCell>Título</TableCell>
                  <TableCell sx={{ width: 84 }}>Versão</TableCell>
                  <TableCell align="right" sx={{ width: 80 }}>
                    Peso
                  </TableCell>
                  <TableCell sx={{ width: 100 }}>Status</TableCell>
                  <TableCell align="right" sx={{ width: 250 }}>
                    Ações
                  </TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {itensCatalogo.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={7} sx={{ py: 3 }}>
                      <Typography variant="body2" color="text.secondary">
                        Nenhuma atividade neste filtro. Cadastre acima ou altere o tipo.
                      </Typography>
                    </TableCell>
                  </TableRow>
                )}
                {itensCatalogo.map((c) => (
                  <TableRow key={c.id} hover>
                    <TableCell sx={{ fontWeight: 600 }}>
                      {tiposQuery.data?.items.find((t) => t.id === c.tipo_negocio_id)?.codigo ??
                        c.tipo_negocio_id}
                    </TableCell>
                    <TableCell
                      sx={{
                        fontFamily: 'monospace',
                        fontSize: 12,
                        fontVariantNumeric: 'tabular-nums',
                      }}
                    >
                      <Box sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.5 }}>
                        <span>{c.uuid}</span>
                        <Tooltip title="Copiar UUID">
                          <IconButton
                            size="small"
                            aria-label={`Copiar UUID de ${c.titulo}`}
                            onClick={() => void navigator.clipboard.writeText(c.uuid)}
                          >
                            <ContentCopyIcon fontSize="inherit" />
                          </IconButton>
                        </Tooltip>
                      </Box>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" sx={{ fontWeight: 500 }}>
                        {c.titulo}
                      </Typography>
                      {c.descricao && (
                        <Typography
                          variant="caption"
                          color="text.secondary"
                          sx={{ display: 'block' }}
                        >
                          {c.descricao}
                        </Typography>
                      )}
                    </TableCell>
                    <TableCell>
                      <Chip
                        size="small"
                        label={`v${c.versao ?? 1}`}
                        variant="outlined"
                        color="primary"
                        sx={{ fontVariantNumeric: 'tabular-nums', fontWeight: 600 }}
                      />
                    </TableCell>
                    <TableCell
                      align="right"
                      sx={{ fontVariantNumeric: 'tabular-nums', color: 'text.secondary' }}
                    >
                      {c.peso}
                    </TableCell>
                    <TableCell>
                      <Chip
                        size="small"
                        label={c.ativa ? 'Ativa' : 'Inativa'}
                        color={c.ativa ? 'success' : 'default'}
                        variant="outlined"
                      />
                    </TableCell>
                    <TableCell align="right">
                      <Box sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.75 }}>
                        <Tooltip title="Histórico de versões">
                          <IconButton
                            size="small"
                            aria-label={`Histórico de versões de ${c.titulo}`}
                            onClick={() => abrirDialogHistorico(c)}
                          >
                            <HistoryOutlinedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                        <Tooltip title="Baixar PDF PTA001">
                          <IconButton
                            size="small"
                            aria-label={`Baixar PDF PTA001 de ${c.titulo}`}
                            disabled={baixandoPdfId === c.id}
                            onClick={() => void handleBaixarPtaPdf(c)}
                          >
                            <PictureAsPdfOutlinedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                        <Button
                          size="small"
                          variant="outlined"
                          aria-label={`Editar ${c.titulo}`}
                          onClick={() => abrirDialogEdicao(c)}
                        >
                          Editar
                        </Button>
                        {c.ativa ? (
                          <Button
                            size="small"
                            color="error"
                            variant="outlined"
                            aria-label={`Desativar ${c.titulo}`}
                            onClick={() => setDesativando(c)}
                          >
                            Desativar
                          </Button>
                        ) : (
                          <Button
                            size="small"
                            color="success"
                            variant="outlined"
                            aria-label={`Reativar ${c.titulo}`}
                            disabled={editarMutation.isPending}
                            onClick={() =>
                              editarMutation.mutate({ id: c.id, body: { ativa: true } })
                            }
                          >
                            Reativar
                          </Button>
                        )}
                      </Box>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Paper>

      <Dialog
        open={Boolean(editando)}
        onClose={() => setEditando(null)}
        fullWidth
        maxWidth="md"
        aria-labelledby="dialog-editar-catalogo-titulo"
      >
        <DialogTitle id="dialog-editar-catalogo-titulo">
          Editar atividade do catálogo{editando ? ` (v${editando.versao ?? 1})` : ''}
        </DialogTitle>
        <DialogContent sx={{ pt: 1 }}>
          <CamposPtaAbas
            idPrefixo="editar-pta"
            abaAtiva={abaEditar}
            onMudarAba={setAbaEditar}
            form={formEditar}
            onAlterarCampo={(campo, valor) =>
              setFormEditar((prev) => ({ ...prev, [campo]: valor }))
            }
          />
          {erroEditar && (
            <Alert severity="error" sx={{ mt: 2 }}>
              {erroEditar}
            </Alert>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditando(null)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={!formEditar.titulo.trim() || editarMutation.isPending}
            onClick={() => {
              if (!editando) return
              editarMutation.mutate({
                id: editando.id,
                body: {
                  titulo: formEditar.titulo.trim(),
                  descricao: formEditar.descricao.trim() || null,
                  peso: formEditar.peso.trim() || '1.0',
                  ...montarCamposPtaParaEdicao(formEditar),
                },
              })
            }}
          >
            {editarMutation.isPending ? 'Salvando…' : 'Salvar alterações'}
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={Boolean(historicoItem)}
        onClose={() => setHistoricoItem(null)}
        fullWidth
        maxWidth="md"
        aria-labelledby="dialog-historico-catalogo-titulo"
      >
        <DialogTitle id="dialog-historico-catalogo-titulo">
          Histórico de versões — {historicoItem?.titulo}
        </DialogTitle>
        <DialogContent dividers>
          {historicoQuery.isLoading ? (
            <Box sx={{ py: 4, display: 'flex', justifyContent: 'center' }}>
              <CircularProgress size={28} />
            </Box>
          ) : erroHistorico ? (
            <Alert
              severity="error"
              action={
                <Button color="inherit" size="small" onClick={() => void historicoQuery.refetch()}>
                  Tentar novamente
                </Button>
              }
            >
              {erroHistorico}
            </Alert>
          ) : versoesHistorico.length === 0 ? (
            <Typography variant="body2" color="text.secondary" sx={{ py: 2 }}>
              Nenhuma versão anterior registrada para esta atividade. Novas revisões serão gravadas
              automaticamente ao salvar alterações de conteúdo.
            </Typography>
          ) : (
            <Stack spacing={2}>
              {versoesHistorico.map((v) => (
                <Paper key={v.id} variant="outlined" sx={{ p: 2 }}>
                  <Box
                    sx={{
                      display: 'flex',
                      flexWrap: 'wrap',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 1,
                      mb: 1,
                    }}
                  >
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Chip
                        size="small"
                        label={`v${v.versao}`}
                        color="primary"
                        variant="outlined"
                        sx={{ fontVariantNumeric: 'tabular-nums', fontWeight: 600 }}
                      />
                      <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                        {v.titulo}
                      </Typography>
                    </Box>
                    <Typography
                      variant="caption"
                      color="text.secondary"
                      sx={{ fontVariantNumeric: 'tabular-nums' }}
                    >
                      Alterado em {formatarData(v.alterado_em)}
                    </Typography>
                  </Box>

                  {v.objetivo && (
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>
                      <strong>Objetivo:</strong> {v.objetivo}
                    </Typography>
                  )}
                  {v.teste_modelo && (
                    <Typography variant="body2" color="text.secondary">
                      <strong>Testes realizados (modelo):</strong> {v.teste_modelo}
                    </Typography>
                  )}
                  {!v.objetivo && !v.teste_modelo && v.descricao && (
                    <Typography variant="body2" color="text.secondary">
                      <strong>Descrição:</strong> {v.descricao}
                    </Typography>
                  )}
                </Paper>
              ))}
            </Stack>
          )}
        </DialogContent>
        <DialogActions sx={{ justifyContent: 'space-between', px: 3 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            {totalPaginasHistorico > 1 && (
              <>
                <Button
                  size="small"
                  disabled={historicoPage <= 1 || historicoQuery.isFetching}
                  onClick={() => setHistoricoPage((p) => Math.max(1, p - 1))}
                >
                  Anterior
                </Button>
                <Typography
                  variant="caption"
                  color="text.secondary"
                  sx={{ fontVariantNumeric: 'tabular-nums' }}
                >
                  Página {historicoPage} de {totalPaginasHistorico}
                </Typography>
                <Button
                  size="small"
                  disabled={historicoPage >= totalPaginasHistorico || historicoQuery.isFetching}
                  onClick={() => setHistoricoPage((p) => p + 1)}
                >
                  Próxima
                </Button>
              </>
            )}
          </Box>
          <Button onClick={() => setHistoricoItem(null)}>Fechar</Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={Boolean(desativando)}
        onClose={() => setDesativando(null)}
        fullWidth
        maxWidth="xs"
        aria-labelledby="dialog-desativar-catalogo-titulo"
      >
        <DialogTitle id="dialog-desativar-catalogo-titulo">Desativar atividade</DialogTitle>
        <DialogContent>
          <Typography variant="body2">
            Deseja desativar a atividade <strong>{desativando?.titulo}</strong>? Ela deixará de
            entrar em novos pacotes de unidade, preservando o histórico de relatórios existentes.
          </Typography>
          {erroDesativar && (
            <Alert severity="error" sx={{ mt: 2 }}>
              {erroDesativar}
            </Alert>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDesativando(null)}>Cancelar</Button>
          <Button
            variant="contained"
            color="error"
            disabled={desativarMutation.isPending}
            onClick={() => {
              if (desativando) desativarMutation.mutate(desativando.id)
            }}
          >
            {desativarMutation.isPending ? 'Desativando…' : 'Confirmar desativação'}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  )
}
