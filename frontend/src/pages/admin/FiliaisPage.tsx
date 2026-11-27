import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Checkbox from '@mui/material/Checkbox'
import Chip from '@mui/material/Chip'
import CircularProgress from '@mui/material/CircularProgress'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Divider from '@mui/material/Divider'
import FormControlLabel from '@mui/material/FormControlLabel'
import FormGroup from '@mui/material/FormGroup'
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
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import {
  atualizarFilial,
  criarFilial,
  desativarFilial,
  listarFiliais,
} from '../../api/cadastros'
import { ApiError } from '../../api/client'
import { listarCatalogoAtividades, listarTiposNegocio } from '../../api/identidade'
import { useAuth } from '../../auth/useAuth'
import { AppShell } from '../../components/AppShell'
import type { FilialOutput } from '../../types/api'

type FiltroStatusFilial = 'TODAS' | 'ATIVAS' | 'INATIVAS'

export function FiliaisPage() {
  const { token } = useAuth()
  const queryClient = useQueryClient()
  const [nome, setNome] = useState('')
  const [cidade, setCidade] = useState('')
  const [tipoId, setTipoId] = useState<number | ''>('')
  const [desmarcados, setDesmarcados] = useState<Set<number>>(new Set())

  const [filtroStatus, setFiltroStatus] = useState<FiltroStatusFilial>('TODAS')
  const [busca, setBusca] = useState('')

  const [editando, setEditando] = useState<FilialOutput | null>(null)
  const [editNome, setEditNome] = useState('')
  const [editCidade, setEditCidade] = useState('')
  const [editTipoId, setEditTipoId] = useState<number | ''>('')
  const [editCatalogoIds, setEditCatalogoIds] = useState<Set<number>>(new Set())

  const [desativando, setDesativando] = useState<FilialOutput | null>(null)

  const tiposQuery = useQuery({
    queryKey: ['tipos-negocio'],
    enabled: Boolean(token),
    queryFn: () => listarTiposNegocio(token!),
  })

  const catalogoQuery = useQuery({
    queryKey: ['catalogo-atividades', 'filial-form', tipoId],
    enabled: Boolean(token) && tipoId !== '',
    queryFn: () => listarCatalogoAtividades(token!, tipoId as number),
  })

  const catalogoEdicaoQuery = useQuery({
    queryKey: ['catalogo-atividades', 'filial-edit', editTipoId],
    enabled: Boolean(token) && editTipoId !== '',
    queryFn: () => listarCatalogoAtividades(token!, editTipoId as number),
  })

  const filtroAtivaParam =
    filtroStatus === 'ATIVAS' ? true : filtroStatus === 'INATIVAS' ? false : null

  const filiaisQuery = useQuery({
    queryKey: ['filiais', 'admin', filtroStatus, busca],
    enabled: Boolean(token),
    queryFn: () =>
      listarFiliais(token!, {
        busca: busca.trim() || undefined,
        ativa: filtroAtivaParam,
      }),
  })

  const itensCatalogo = useMemo(() => catalogoQuery.data?.items ?? [], [catalogoQuery.data])
  const itensCatalogoEdicao = useMemo(
    () => (catalogoEdicaoQuery.data?.items ?? []).filter((c) => c.ativa),
    [catalogoEdicaoQuery.data],
  )

  const catalogoSelecionado = useMemo(() => {
    if (tipoId === '' || !catalogoQuery.data) return new Set<number>()
    return new Set(
      catalogoQuery.data.items
        .filter((c) => c.ativa && !desmarcados.has(c.id))
        .map((c) => c.id),
    )
  }, [tipoId, catalogoQuery.data, desmarcados])

  const criarMutation = useMutation({
    mutationFn: () =>
      criarFilial(token!, {
        nome: nome.trim(),
        cidade: cidade.trim(),
        tipo_negocio_id: Number(tipoId),
        catalogo_padrao_ids: [...catalogoSelecionado],
      }),
    onSuccess: () => {
      setNome('')
      setCidade('')
      setDesmarcados(new Set())
      void queryClient.invalidateQueries({ queryKey: ['filiais'] })
    },
  })

  const editarMutation = useMutation({
    mutationFn: (params: {
      id: number
      body: {
        nome?: string
        cidade?: string
        tipo_negocio_id?: number
        catalogo_padrao_ids?: number[]
        ativa?: boolean
      }
    }) => atualizarFilial(token!, params.id, params.body),
    onSuccess: () => {
      setEditando(null)
      void queryClient.invalidateQueries({ queryKey: ['filiais'] })
    },
  })

  const desativarMutation = useMutation({
    mutationFn: (id: number) => desativarFilial(token!, id),
    onSuccess: () => {
      setDesativando(null)
      void queryClient.invalidateQueries({ queryKey: ['filiais'] })
    },
  })

  const toggleCatalogo = (id: number) => {
    setDesmarcados((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  const toggleCatalogoEdicao = (id: number) => {
    setEditCatalogoIds((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  const abrirEdicao = (filial: FilialOutput) => {
    setEditando(filial)
    setEditNome(filial.nome)
    setEditCidade(filial.cidade)
    setEditTipoId(filial.tipo_negocio_id)
    setEditCatalogoIds(new Set(filial.catalogo_padrao_ids ?? []))
  }

  const erro =
    criarMutation.error instanceof ApiError
      ? criarMutation.error.message
      : criarMutation.error
        ? 'Não foi possível criar a filial.'
        : null

  const erroEdicao =
    editarMutation.error instanceof ApiError
      ? editarMutation.error.message
      : editarMutation.error
        ? 'Não foi possível atualizar a filial.'
        : null

  const erroDesativar =
    desativarMutation.error instanceof ApiError
      ? desativarMutation.error.message
      : desativarMutation.error
        ? 'Não foi possível desativar a filial.'
        : null

  const podeSalvar =
    nome.trim() &&
    cidade.trim() &&
    tipoId !== '' &&
    catalogoSelecionado.size > 0 &&
    !criarMutation.isPending

  const itensFiliais = filiaisQuery.data?.items ?? []

  return (
    <AppShell>
      <Typography variant="h5" component="h1" sx={{ mb: 1, fontWeight: 700 }}>
        Unidades (filiais)
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        O código da unidade é gerado automaticamente (1, 2, 3…). Selecione o pacote de atividades
        padrão aplicado a cada nova auditoria nesta filial.
      </Typography>
      <Paper sx={{ p: 2.5, mb: 3 }}>
        <Typography variant="subtitle2" sx={{ mb: 1.5, fontWeight: 600 }}>
          Nova unidade (filial)
        </Typography>
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', md: '1fr 1fr 240px' },
            gap: 2,
            alignItems: 'start',
          }}
        >
          <TextField
            label="Nome"
            size="small"
            fullWidth
            required
            value={nome}
            onChange={(e) => setNome(e.target.value)}
          />
          <TextField
            label="Cidade"
            size="small"
            fullWidth
            required
            value={cidade}
            onChange={(e) => setCidade(e.target.value)}
          />
          <TextField
            select
            label="Tipo de negócio"
            size="small"
            fullWidth
            required
            value={tipoId}
            onChange={(e) => {
              setTipoId(e.target.value === '' ? '' : Number(e.target.value))
              setDesmarcados(new Set())
            }}
          >
            {(tiposQuery.data?.items ?? []).map((t) => (
              <MenuItem key={t.id} value={t.id}>
                {t.codigo} — {t.nome}
              </MenuItem>
            ))}
          </TextField>
        </Box>
        {tipoId !== '' && (
          <Box sx={{ mt: 2 }}>
            <Typography variant="subtitle2" sx={{ mb: 1 }}>
              Atividades padrão da unidade
            </Typography>
            {catalogoQuery.isLoading && <CircularProgress size={24} />}
            {!catalogoQuery.isLoading && itensCatalogo.length === 0 && (
              <Alert severity="warning">
                Não há atividades ativas para este tipo. Cadastre em{' '}
                <Link component={RouterLink} to="/admin/catalogo-atividades">
                  Atividades padrão
                </Link>{' '}
                (use o tipo <strong>GERAL</strong> se a unidade for geral).
              </Alert>
            )}
            <FormGroup>
              {itensCatalogo.map((item) => (
                <FormControlLabel
                  key={item.id}
                  control={
                    <Checkbox
                      checked={catalogoSelecionado.has(item.id)}
                      onChange={() => toggleCatalogo(item.id)}
                    />
                  }
                  label={`${item.titulo} (${item.uuid.slice(0, 8)}…)`}
                />
              ))}
            </FormGroup>
          </Box>
        )}
        <Box sx={{ mt: 2 }}>
          <Button
            variant="contained"
            disabled={!podeSalvar}
            onClick={() => criarMutation.mutate()}
            sx={{ height: 40, px: 2.5 }}
          >
            {criarMutation.isPending ? 'Salvando…' : 'Incluir filial'}
          </Button>
        </Box>
        {erro && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {erro}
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
              label="Status"
              size="small"
              sx={{ minWidth: 160 }}
              value={filtroStatus}
              onChange={(e) => setFiltroStatus(e.target.value as FiltroStatusFilial)}
            >
              <MenuItem value="TODAS">Todas</MenuItem>
              <MenuItem value="ATIVAS">Ativas</MenuItem>
              <MenuItem value="INATIVAS">Inativas</MenuItem>
            </TextField>
            <TextField
              label="Buscar por nome ou cidade"
              size="small"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              sx={{ minWidth: 240, flex: { xs: '1 1 100%', sm: '0 1 300px' } }}
            />
          </Box>
          <Typography
            variant="caption"
            color="text.secondary"
            sx={{ fontVariantNumeric: 'tabular-nums' }}
          >
            {filiaisQuery.data
              ? `${itensFiliais.length} ${itensFiliais.length === 1 ? 'unidade cadastrada' : 'unidades cadastradas'}`
              : ''}
          </Typography>
        </Box>

        <Divider />

        {filiaisQuery.isLoading ? (
          <Box sx={{ p: 4, display: 'flex', justifyContent: 'center' }}>
            <CircularProgress size={28} />
          </Box>
        ) : (
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell sx={{ width: 96 }}>Código</TableCell>
                  <TableCell>Nome</TableCell>
                  <TableCell>Cidade</TableCell>
                  <TableCell>Tipo de negócio</TableCell>
                  <TableCell sx={{ width: 140 }}>Pacote padrão</TableCell>
                  <TableCell sx={{ width: 110 }}>Status</TableCell>
                  <TableCell align="right" sx={{ width: 190 }}>
                    Ações
                  </TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {itensFiliais.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={7} sx={{ py: 3 }}>
                      <Typography variant="body2" color="text.secondary">
                        Nenhuma filial encontrada.
                      </Typography>
                    </TableCell>
                  </TableRow>
                )}
                {itensFiliais.map((f) => {
                  const tipo = tiposQuery.data?.items.find((t) => t.id === f.tipo_negocio_id)
                  const qtdPacote = (f.catalogo_padrao_ids ?? []).length
                  return (
                    <TableRow key={f.id} hover>
                      <TableCell sx={{ fontVariantNumeric: 'tabular-nums', fontWeight: 600 }}>
                        {f.codigo}
                      </TableCell>
                      <TableCell>{f.nome}</TableCell>
                      <TableCell>{f.cidade}</TableCell>
                      <TableCell>
                        {tipo ? `${tipo.codigo} — ${tipo.nome}` : f.tipo_negocio_id}
                      </TableCell>
                      <TableCell sx={{ fontVariantNumeric: 'tabular-nums' }}>
                        {qtdPacote} {qtdPacote === 1 ? 'atividade' : 'atividades'}
                      </TableCell>
                      <TableCell>
                        <Chip
                          size="small"
                          label={f.ativa ? 'Ativa' : 'Inativa'}
                          color={f.ativa ? 'success' : 'default'}
                          variant="outlined"
                        />
                      </TableCell>
                      <TableCell align="right">
                        <Box sx={{ display: 'inline-flex', gap: 1 }}>
                          <Button
                            size="small"
                            variant="outlined"
                            aria-label={`Editar ${f.nome}`}
                            onClick={() => abrirEdicao(f)}
                          >
                            Editar
                          </Button>
                          {f.ativa ? (
                            <Button
                              size="small"
                              color="error"
                              variant="outlined"
                              aria-label={`Desativar ${f.nome}`}
                              onClick={() => setDesativando(f)}
                            >
                              Desativar
                            </Button>
                          ) : (
                            <Button
                              size="small"
                              color="success"
                              variant="outlined"
                              aria-label={`Reativar ${f.nome}`}
                              disabled={editarMutation.isPending}
                              onClick={() =>
                                editarMutation.mutate({ id: f.id, body: { ativa: true } })
                              }
                            >
                              Reativar
                            </Button>
                          )}
                        </Box>
                      </TableCell>
                    </TableRow>
                  )
                })}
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
        aria-labelledby="dialog-editar-filial-titulo"
      >
        <DialogTitle id="dialog-editar-filial-titulo">Editar unidade (filial)</DialogTitle>
        <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: 2 }}>
          <TextField
            label="Nome"
            size="small"
            fullWidth
            required
            value={editNome}
            onChange={(e) => setEditNome(e.target.value)}
            sx={{ mt: 1 }}
          />
          <TextField
            label="Cidade"
            size="small"
            fullWidth
            required
            value={editCidade}
            onChange={(e) => setEditCidade(e.target.value)}
          />
          <TextField
            select
            label="Tipo de negócio"
            size="small"
            fullWidth
            required
            value={editTipoId}
            onChange={(e) => {
              const novoTipo = e.target.value === '' ? '' : Number(e.target.value)
              setEditTipoId(novoTipo)
              setEditCatalogoIds(new Set())
            }}
          >
            {(tiposQuery.data?.items ?? []).map((t) => (
              <MenuItem key={t.id} value={t.id}>
                {t.codigo} — {t.nome}
              </MenuItem>
            ))}
          </TextField>

          <Box>
            <Typography variant="subtitle2" sx={{ mb: 1 }}>
              Pacote de atividades padrão da unidade
            </Typography>
            {catalogoEdicaoQuery.isLoading ? (
              <CircularProgress size={22} />
            ) : itensCatalogoEdicao.length === 0 ? (
              <Alert severity="warning">
                Nenhuma atividade ativa para o tipo de negócio selecionado.
              </Alert>
            ) : (
              <FormGroup>
                {itensCatalogoEdicao.map((item) => (
                  <FormControlLabel
                    key={item.id}
                    control={
                      <Checkbox
                        checked={editCatalogoIds.has(item.id)}
                        onChange={() => toggleCatalogoEdicao(item.id)}
                      />
                    }
                    label={`${item.titulo} (${item.uuid.slice(0, 8)}…)`}
                  />
                ))}
              </FormGroup>
            )}
          </Box>
          {erroEdicao && <Alert severity="error">{erroEdicao}</Alert>}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditando(null)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={
              !editNome.trim() ||
              !editCidade.trim() ||
              editTipoId === '' ||
              editCatalogoIds.size === 0 ||
              editarMutation.isPending
            }
            onClick={() => {
              if (!editando) return
              editarMutation.mutate({
                id: editando.id,
                body: {
                  nome: editNome.trim(),
                  cidade: editCidade.trim(),
                  tipo_negocio_id: Number(editTipoId),
                  catalogo_padrao_ids: [...editCatalogoIds],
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
        aria-labelledby="dialog-desativar-filial-titulo"
      >
        <DialogTitle id="dialog-desativar-filial-titulo">Desativar unidade</DialogTitle>
        <DialogContent>
          <Typography variant="body2">
            Deseja desativar a filial <strong>{desativando?.nome}</strong>? Novas auditorias não
            poderão ser abertas para esta unidade enquanto estiver inativa.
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
