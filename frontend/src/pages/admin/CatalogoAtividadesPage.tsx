import ContentCopyIcon from '@mui/icons-material/ContentCopy'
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
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import TextField from '@mui/material/TextField'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { ApiError } from '../../api/client'
import {
  atualizarCatalogoAtividade,
  criarCatalogoAtividade,
  desativarCatalogoAtividade,
  listarCatalogoAtividades,
  listarTiposNegocio,
} from '../../api/identidade'
import { useAuth } from '../../auth/useAuth'
import { AppShell } from '../../components/AppShell'
import type { CatalogoAtividadePadraoOutput } from '../../types/api'

type FiltroStatusCatalogo = 'TODAS' | 'ATIVAS' | 'INATIVAS'

export function CatalogoAtividadesPage() {
  const { token } = useAuth()
  const queryClient = useQueryClient()
  const [tipoCadastroEscolha, setTipoCadastroEscolha] = useState<number | '' | undefined>(
    undefined,
  )
  const [filtroTipoEscolha, setFiltroTipoEscolha] = useState<number | '' | undefined>(undefined)
  const [filtroStatus, setFiltroStatus] = useState<FiltroStatusCatalogo>('TODAS')
  const [busca, setBusca] = useState('')
  const [titulo, setTitulo] = useState('')
  const [descricao, setDescricao] = useState('')
  const [peso, setPeso] = useState('1.0')

  const [editando, setEditando] = useState<CatalogoAtividadePadraoOutput | null>(null)
  const [editTitulo, setEditTitulo] = useState('')
  const [editDescricao, setEditDescricao] = useState('')
  const [editPeso, setEditPeso] = useState('1.0')

  const [desativando, setDesativando] = useState<CatalogoAtividadePadraoOutput | null>(null)

  const tiposQuery = useQuery({
    queryKey: ['tipos-negocio'],
    enabled: Boolean(token),
    queryFn: () => listarTiposNegocio(token!),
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
    queryKey: ['catalogo-atividades', filtroTipoId, filtroStatus, busca],
    enabled: Boolean(token),
    queryFn: () =>
      listarCatalogoAtividades(token!, filtroTipoId === '' ? undefined : filtroTipoId, {
        busca: busca.trim() || undefined,
        ativa: filtroAtivaParam,
      }),
  })

  const criarMutation = useMutation({
    mutationFn: () =>
      criarCatalogoAtividade(token!, {
        tipo_negocio_id: Number(tipoCadastroId),
        titulo: titulo.trim(),
        descricao: descricao.trim() || undefined,
        peso: peso.trim() || '1.0',
      }),
    onSuccess: () => {
      setTitulo('')
      setDescricao('')
      setPeso('1.0')
      void queryClient.invalidateQueries({ queryKey: ['catalogo-atividades'] })
    },
  })

  const editarMutation = useMutation({
    mutationFn: (params: {
      id: number
      body: { titulo?: string; descricao?: string | null; peso?: string; ativa?: boolean }
    }) => atualizarCatalogoAtividade(token!, params.id, params.body),
    onSuccess: () => {
      setEditando(null)
      void queryClient.invalidateQueries({ queryKey: ['catalogo-atividades'] })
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
    setEditTitulo(item.titulo)
    setEditDescricao(item.descricao ?? '')
    setEditPeso(String(item.peso))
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

  const tipoSelecionado = tiposQuery.data?.items.find((t) => t.id === tipoCadastroId)
  const itensCatalogo = catalogoQuery.data?.items ?? []

  return (
    <AppShell>
      <Typography variant="h5" component="h1" sx={{ mb: 0.75, fontWeight: 700 }}>
        Atividades padrão (catálogo)
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3, maxWidth: '85ch' }}>
        Cadastre aqui as atividades reutilizáveis. Cada item pertence a um{' '}
        <strong>tipo de negócio</strong> — use <strong>GERAL</strong> para atividades comuns a
        todas as unidades. Depois, vincule o pacote em{' '}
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
            mb: 2,
          }}
        >
          <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
            Nova atividade no catálogo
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
            if (tipoCadastroId !== '' && titulo.trim() && !criarMutation.isPending) {
              criarMutation.mutate()
            }
          }}
          sx={{
            display: 'grid',
            gridTemplateColumns: {
              xs: '1fr',
              md: '200px minmax(200px, 1fr) minmax(220px, 1.2fr) 110px auto',
            },
            gap: 2,
            alignItems: 'start',
          }}
        >
          <TextField
            select
            label="Tipo de negócio"
            size="small"
            fullWidth
            value={tipoCadastroId}
            onChange={(e) => {
              const novoId = e.target.value === '' ? '' : Number(e.target.value)
              setTipoCadastroEscolha(novoId)
              if (novoId !== '') setFiltroTipoEscolha(novoId)
            }}
          >
            <MenuItem value="">Selecione…</MenuItem>
            {tiposQuery.data?.items.map((t) => (
              <MenuItem key={t.id} value={t.id}>
                {t.codigo} — {t.nome}
              </MenuItem>
            ))}
          </TextField>

          <TextField
            label="Título da atividade"
            value={titulo}
            onChange={(e) => setTitulo(e.target.value)}
            size="small"
            fullWidth
            required
          />

          <TextField
            label="Procedimento / descrição (opcional)"
            value={descricao}
            onChange={(e) => setDescricao(e.target.value)}
            size="small"
            fullWidth
          />

          <TextField
            label="Peso"
            type="number"
            value={peso}
            onChange={(e) => setPeso(e.target.value)}
            size="small"
            fullWidth
            slotProps={{ htmlInput: { min: '0.001', max: '999.999', step: '0.1' } }}
          />

          <Button
            type="submit"
            variant="contained"
            disabled={tipoCadastroId === '' || !titulo.trim() || criarMutation.isPending}
            sx={{ height: 40, px: 2.5, whiteSpace: 'nowrap' }}
          >
            {criarMutation.isPending ? 'Salvando…' : 'Cadastrar atividade'}
          </Button>
        </Box>

        {erroCriar && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {erroCriar}
          </Alert>
        )}
      </Paper>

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
                  <TableCell sx={{ width: 110 }}>Tipo</TableCell>
                  <TableCell sx={{ width: 320 }}>Identificador (UUID)</TableCell>
                  <TableCell>Título</TableCell>
                  <TableCell align="right" sx={{ width: 90 }}>
                    Peso
                  </TableCell>
                  <TableCell sx={{ width: 110 }}>Status</TableCell>
                  <TableCell align="right" sx={{ width: 190 }}>
                    Ações
                  </TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {itensCatalogo.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={6} sx={{ py: 3 }}>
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
                      <Box sx={{ display: 'inline-flex', gap: 1 }}>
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
        maxWidth="sm"
        aria-labelledby="dialog-editar-catalogo-titulo"
      >
        <DialogTitle id="dialog-editar-catalogo-titulo">Editar atividade do catálogo</DialogTitle>
        <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: 2 }}>
          <TextField
            label="Título da atividade"
            value={editTitulo}
            onChange={(e) => setEditTitulo(e.target.value)}
            size="small"
            fullWidth
            required
            sx={{ mt: 1 }}
          />
          <TextField
            label="Procedimento / descrição"
            value={editDescricao}
            onChange={(e) => setEditDescricao(e.target.value)}
            size="small"
            fullWidth
            multiline
            minRows={2}
          />
          <TextField
            label="Peso"
            type="number"
            value={editPeso}
            onChange={(e) => setEditPeso(e.target.value)}
            size="small"
            fullWidth
            slotProps={{ htmlInput: { min: '0.001', max: '999.999', step: '0.1' } }}
          />
          {erroEditar && <Alert severity="error">{erroEditar}</Alert>}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditando(null)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={!editTitulo.trim() || editarMutation.isPending}
            onClick={() => {
              if (!editando) return
              editarMutation.mutate({
                id: editando.id,
                body: {
                  titulo: editTitulo.trim(),
                  descricao: editDescricao.trim() || null,
                  peso: editPeso.trim() || '1.0',
                },
              })
            }}
          >
            {editarMutation.isPending ? 'Salvando…' : 'Salvar alterações'}
          </Button>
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
    </AppShell>
  )
}
