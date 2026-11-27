import ContentCopyIcon from '@mui/icons-material/ContentCopy'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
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
  criarCatalogoAtividade,
  listarCatalogoAtividades,
  listarTiposNegocio,
} from '../../api/identidade'
import { useAuth } from '../../auth/useAuth'
import { AppShell } from '../../components/AppShell'

export function CatalogoAtividadesPage() {
  const { token } = useAuth()
  const queryClient = useQueryClient()
  const [tipoCadastroEscolha, setTipoCadastroEscolha] = useState<number | '' | undefined>(
    undefined,
  )
  const [filtroTipoEscolha, setFiltroTipoEscolha] = useState<number | '' | undefined>(undefined)
  const [titulo, setTitulo] = useState('')
  const [descricao, setDescricao] = useState('')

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

  const catalogoQuery = useQuery({
    queryKey: ['catalogo-atividades', filtroTipoId],
    enabled: Boolean(token),
    queryFn: () =>
      listarCatalogoAtividades(token!, filtroTipoId === '' ? undefined : filtroTipoId),
  })

  const criarMutation = useMutation({
    mutationFn: () =>
      criarCatalogoAtividade(token!, {
        tipo_negocio_id: Number(tipoCadastroId),
        titulo: titulo.trim(),
        descricao: descricao.trim() || undefined,
        peso: '1.0',
      }),
    onSuccess: () => {
      setTitulo('')
      setDescricao('')
      void queryClient.invalidateQueries({ queryKey: ['catalogo-atividades'] })
    },
  })

  const erroCriar =
    criarMutation.error instanceof ApiError
      ? criarMutation.error.message
      : criarMutation.error
        ? 'Não foi possível incluir a atividade no catálogo.'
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
              md: '220px minmax(220px, 1fr) minmax(240px, 1.3fr) auto',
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
          <TextField
            select
            label="Filtrar listagem"
            size="small"
            sx={{ minWidth: 240 }}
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
                  <TableCell sx={{ width: 120 }}>Tipo</TableCell>
                  <TableCell sx={{ width: 340 }}>Identificador (UUID)</TableCell>
                  <TableCell>Título</TableCell>
                  <TableCell align="right" sx={{ width: 96 }}>
                    Peso
                  </TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {itensCatalogo.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={4} sx={{ py: 3 }}>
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
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Paper>
    </AppShell>
  )
}