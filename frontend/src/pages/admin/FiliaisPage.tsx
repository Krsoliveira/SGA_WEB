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
import Switch from '@mui/material/Switch'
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
import { useDebouncedValue } from '../../hooks/useDebouncedValue'
import type { FilialCatalogoItem, FilialOutput } from '../../types/api'

type FiltroStatusFilial = 'TODAS' | 'ATIVAS' | 'INATIVAS'

const OPCOES_TRATAMENTO = ['Sr.', 'Sra.', 'Gestor'] as const

const formatarCidadeUf = (cidade: string, uf?: string | null) =>
  uf?.trim() ? `${cidade} / ${uf.trim().toUpperCase()}` : cidade

const formatarGestor = (nome?: string | null, tratamento?: string | null) => {
  if (!nome?.trim()) return '—'
  return tratamento?.trim() ? `${tratamento.trim()} ${nome.trim()}` : nome.trim()
}

export function FiliaisPage() {
  const { token } = useAuth()
  const queryClient = useQueryClient()
  const [nome, setNome] = useState('')
  const [cidade, setCidade] = useState('')
  const [uf, setUf] = useState('')
  const [gestorNome, setGestorNome] = useState('')
  const [gestorTratamento, setGestorTratamento] = useState('')
  const [centroCusto, setCentroCusto] = useState('')
  const [tipoId, setTipoId] = useState<number | ''>('')
  const [desmarcados, setDesmarcados] = useState<Set<number>>(new Set())
  const [opcionais, setOpcionais] = useState<Set<number>>(new Set())

  const [filtroStatus, setFiltroStatus] = useState<FiltroStatusFilial>('TODAS')
  const [busca, setBusca] = useState('')
  const buscaDebounced = useDebouncedValue(busca, 300)

  const [editando, setEditando] = useState<FilialOutput | null>(null)
  const [editNome, setEditNome] = useState('')
  const [editCidade, setEditCidade] = useState('')
  const [editUf, setEditUf] = useState('')
  const [editGestorNome, setEditGestorNome] = useState('')
  const [editGestorTratamento, setEditGestorTratamento] = useState('')
  const [editCentroCusto, setEditCentroCusto] = useState('')
  const [editTipoId, setEditTipoId] = useState<number | ''>('')
  const [editCatalogoIds, setEditCatalogoIds] = useState<Set<number>>(new Set())
  const [editOpcionais, setEditOpcionais] = useState<Set<number>>(new Set())

  const [desativando, setDesativando] = useState<FilialOutput | null>(null)

  const tiposQuery = useQuery({
    queryKey: ['tipos-negocio'],
    enabled: Boolean(token),
    queryFn: () => listarTiposNegocio(token!),
    staleTime: 5 * 60_000,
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
    queryKey: ['filiais', 'admin', filtroStatus, buscaDebounced],
    enabled: Boolean(token),
    queryFn: () =>
      listarFiliais(token!, {
        busca: buscaDebounced.trim() || undefined,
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
    mutationFn: () => {
      const ids = [...catalogoSelecionado]
      const catalogoItens: FilialCatalogoItem[] = ids.map((id) => ({
        catalogo_atividade_id: id,
        obrigatoria: !opcionais.has(id),
      }))
      return criarFilial(token!, {
        nome: nome.trim(),
        cidade: cidade.trim(),
        uf: uf.trim() ? uf.trim().toUpperCase() : null,
        gestor_nome: gestorNome.trim() || null,
        gestor_tratamento: gestorTratamento || null,
        centro_custo: centroCusto.trim() || null,
        tipo_negocio_id: Number(tipoId),
        catalogo_padrao_ids: ids,
        catalogo_itens: catalogoItens,
      })
    },
    onSuccess: () => {
      setNome('')
      setCidade('')
      setUf('')
      setGestorNome('')
      setGestorTratamento('')
      setCentroCusto('')
      setDesmarcados(new Set())
      setOpcionais(new Set())
      void queryClient.invalidateQueries({ queryKey: ['filiais'] })
    },
  })

  const editarMutation = useMutation({
    mutationFn: (params: {
      id: number
      body: {
        nome?: string
        cidade?: string
        uf?: string | null
        gestor_nome?: string | null
        gestor_tratamento?: string | null
        centro_custo?: string | null
        tipo_negocio_id?: number
        catalogo_padrao_ids?: number[]
        catalogo_itens?: FilialCatalogoItem[]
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

  const toggleObrigatoria = (id: number) => {
    setOpcionais((prev) => {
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

  const toggleObrigatoriaEdicao = (id: number) => {
    setEditOpcionais((prev) => {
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
    setEditUf(filial.uf ?? '')
    setEditGestorNome(filial.gestor_nome ?? '')
    setEditGestorTratamento(filial.gestor_tratamento ?? '')
    setEditCentroCusto(filial.centro_custo ?? '')
    setEditTipoId(filial.tipo_negocio_id)
    const ids =
      filial.catalogo_itens && filial.catalogo_itens.length > 0
        ? filial.catalogo_itens.map((i) => i.catalogo_atividade_id)
        : (filial.catalogo_padrao_ids ?? [])
    setEditCatalogoIds(new Set(ids))
    setEditOpcionais(
      new Set(
        (filial.catalogo_itens ?? [])
          .filter((i) => !i.obrigatoria)
          .map((i) => i.catalogo_atividade_id),
      ),
    )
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

  const ufInvalida = uf.trim().length > 0 && !/^[A-Z]{2}$/.test(uf.trim())
  const editUfInvalida = editUf.trim().length > 0 && !/^[A-Z]{2}$/.test(editUf.trim())

  const podeSalvar =
    nome.trim() &&
    cidade.trim() &&
    !ufInvalida &&
    tipoId !== '' &&
    catalogoSelecionado.size > 0 &&
    !criarMutation.isPending

  const itensFiliais = filiaisQuery.data?.items ?? []

  return (
    <>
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
            gridTemplateColumns: { xs: '1fr', md: '1.2fr 1fr 96px 240px' },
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
            label="UF"
            size="small"
            fullWidth
            value={uf}
            error={ufInvalida}
            helperText={ufInvalida ? '2 letras' : undefined}
            slotProps={{ htmlInput: { maxLength: 2 } }}
            onChange={(e) =>
              setUf(e.target.value.replace(/[^a-zA-Z]/g, '').toUpperCase().slice(0, 2))
            }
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
              setOpcionais(new Set())
            }}
          >
            {(tiposQuery.data?.items ?? []).map((t) => (
              <MenuItem key={t.id} value={t.id}>
                {t.codigo} — {t.nome}
              </MenuItem>
            ))}
          </TextField>
        </Box>
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', md: '160px 1.2fr 1fr' },
            gap: 2,
            mt: 2,
            alignItems: 'start',
          }}
        >
          <TextField
            select
            label="Tratamento"
            size="small"
            fullWidth
            value={gestorTratamento}
            onChange={(e) => setGestorTratamento(e.target.value)}
          >
            <MenuItem value="">Sem tratamento</MenuItem>
            {OPCOES_TRATAMENTO.map((op) => (
              <MenuItem key={op} value={op}>
                {op}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            label="Gestor da unidade"
            size="small"
            fullWidth
            value={gestorNome}
            onChange={(e) => setGestorNome(e.target.value)}
          />
          <TextField
            label="Centro de custo"
            size="small"
            fullWidth
            value={centroCusto}
            onChange={(e) => setCentroCusto(e.target.value)}
          />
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
              {itensCatalogo.map((item) => {
                const selecionada = catalogoSelecionado.has(item.id)
                const obrigatoria = !opcionais.has(item.id)
                return (
                  <Box
                    key={item.id}
                    sx={{
                      display: 'flex',
                      flexWrap: 'wrap',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 1,
                    }}
                  >
                    <FormControlLabel
                      control={
                        <Checkbox
                          checked={selecionada}
                          onChange={() => toggleCatalogo(item.id)}
                        />
                      }
                      label={`${item.titulo} (${item.uuid.slice(0, 8)}…)`}
                    />
                    {selecionada && (
                      <FormControlLabel
                        control={
                          <Switch
                            size="small"
                            checked={obrigatoria}
                            onChange={() => toggleObrigatoria(item.id)}
                            slotProps={{
                              input: { 'aria-label': `Obrigatória: ${item.titulo}` },
                            }}
                          />
                        }
                        label={
                          <Typography variant="caption" color="text.secondary">
                            {obrigatoria ? 'Obrigatória' : 'Opcional'}
                          </Typography>
                        }
                      />
                    )}
                  </Box>
                )
              })}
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
                  <TableCell>Cidade / UF</TableCell>
                  <TableCell>Gestor</TableCell>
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
                    <TableCell colSpan={8} sx={{ py: 3 }}>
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
                      <TableCell>{formatarCidadeUf(f.cidade, f.uf)}</TableCell>
                      <TableCell>{formatarGestor(f.gestor_nome, f.gestor_tratamento)}</TableCell>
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
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', sm: '1fr 110px' },
              gap: 2,
            }}
          >
            <TextField
              label="Cidade"
              size="small"
              fullWidth
              required
              value={editCidade}
              onChange={(e) => setEditCidade(e.target.value)}
            />
            <TextField
              label="UF"
              size="small"
              fullWidth
              value={editUf}
              error={editUfInvalida}
              helperText={editUfInvalida ? '2 letras' : undefined}
              slotProps={{ htmlInput: { maxLength: 2 } }}
              onChange={(e) =>
                setEditUf(e.target.value.replace(/[^a-zA-Z]/g, '').toUpperCase().slice(0, 2))
              }
            />
          </Box>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', sm: '150px 1fr' },
              gap: 2,
            }}
          >
            <TextField
              select
              label="Tratamento"
              size="small"
              fullWidth
              value={editGestorTratamento}
              onChange={(e) => setEditGestorTratamento(e.target.value)}
            >
              <MenuItem value="">Sem tratamento</MenuItem>
              {OPCOES_TRATAMENTO.map((op) => (
                <MenuItem key={op} value={op}>
                  {op}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              label="Gestor da unidade"
              size="small"
              fullWidth
              value={editGestorNome}
              onChange={(e) => setEditGestorNome(e.target.value)}
            />
          </Box>
          <TextField
            label="Centro de custo"
            size="small"
            fullWidth
            value={editCentroCusto}
            onChange={(e) => setEditCentroCusto(e.target.value)}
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
              setEditOpcionais(new Set())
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
                {itensCatalogoEdicao.map((item) => {
                  const selecionada = editCatalogoIds.has(item.id)
                  const obrigatoria = !editOpcionais.has(item.id)
                  return (
                    <Box
                      key={item.id}
                      sx={{
                        display: 'flex',
                        flexWrap: 'wrap',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        gap: 1,
                      }}
                    >
                      <FormControlLabel
                        control={
                          <Checkbox
                            checked={selecionada}
                            onChange={() => toggleCatalogoEdicao(item.id)}
                          />
                        }
                        label={`${item.titulo} (${item.uuid.slice(0, 8)}…)`}
                      />
                      {selecionada && (
                        <FormControlLabel
                          control={
                            <Switch
                              size="small"
                              checked={obrigatoria}
                              onChange={() => toggleObrigatoriaEdicao(item.id)}
                              slotProps={{
                                input: { 'aria-label': `Obrigatória edição: ${item.titulo}` },
                              }}
                            />
                          }
                          label={
                            <Typography variant="caption" color="text.secondary">
                              {obrigatoria ? 'Obrigatória' : 'Opcional'}
                            </Typography>
                          }
                        />
                      )}
                    </Box>
                  )
                })}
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
              editUfInvalida ||
              editTipoId === '' ||
              editCatalogoIds.size === 0 ||
              editarMutation.isPending
            }
            onClick={() => {
              if (!editando) return
              const ids = [...editCatalogoIds]
              editarMutation.mutate({
                id: editando.id,
                body: {
                  nome: editNome.trim(),
                  cidade: editCidade.trim(),
                  uf: editUf.trim() ? editUf.trim().toUpperCase() : null,
                  gestor_nome: editGestorNome.trim() || null,
                  gestor_tratamento: editGestorTratamento || null,
                  centro_custo: editCentroCusto.trim() || null,
                  tipo_negocio_id: Number(editTipoId),
                  catalogo_padrao_ids: ids,
                  catalogo_itens: ids.map((id) => ({
                    catalogo_atividade_id: id,
                    obrigatoria: !editOpcionais.has(id),
                  })),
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
    </>
  )
}
