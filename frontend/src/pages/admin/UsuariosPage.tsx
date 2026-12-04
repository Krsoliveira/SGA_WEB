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
import { ApiError } from '../../api/client'
import {
  atualizarUsuario,
  criarUsuario,
  desativarUsuario,
  listarUsuarios,
} from '../../api/usuarios'
import { useAuth } from '../../auth/useAuth'
import { useDebouncedValue } from '../../hooks/useDebouncedValue'
import type { Role, UsuarioOutput } from '../../types/api'

type FiltroStatusUsuario = 'TODOS' | 'ATIVOS' | 'INATIVOS'

const ROTULO_PERFIL: Record<Role, string> = {
  ADMIN: 'Administrador',
  MANAGER: 'Gestor',
  AUDITOR: 'Auditor',
}

export function UsuariosPage() {
  const { token, usuario: usuarioLogado } = useAuth()
  const queryClient = useQueryClient()
  const isAdmin = usuarioLogado?.role === 'ADMIN'

  const [codigo, setCodigo] = useState('')
  const [nomeCompleto, setNomeCompleto] = useState('')
  const [username, setUsername] = useState('')
  const [senha, setSenha] = useState('')
  const [role, setRole] = useState<Role>('AUDITOR')
  const [gerenteId, setGerenteId] = useState<number | ''>('')
  const [cargoFuncional, setCargoFuncional] = useState('')
  const [dataAdmissao, setDataAdmissao] = useState('')

  const [filtroRole, setFiltroRole] = useState<Role | ''>('')
  const [filtroStatus, setFiltroStatus] = useState<FiltroStatusUsuario>('TODOS')
  const [busca, setBusca] = useState('')
  const buscaDebounced = useDebouncedValue(busca, 300)

  const [editando, setEditando] = useState<UsuarioOutput | null>(null)
  const [editNome, setEditNome] = useState('')
  const [editUsername, setEditUsername] = useState('')
  const [editRole, setEditRole] = useState<Role>('AUDITOR')
  const [editGerenteId, setEditGerenteId] = useState<number | ''>('')
  const [editCargoFuncional, setEditCargoFuncional] = useState('')
  const [editDataAdmissao, setEditDataAdmissao] = useState('')
  const [editNovaSenha, setEditNovaSenha] = useState('')

  const [desativando, setDesativando] = useState<UsuarioOutput | null>(null)

  const filtroAtivoParam =
    filtroStatus === 'ATIVOS' ? true : filtroStatus === 'INATIVOS' ? false : null

  const usuariosQuery = useQuery({
    queryKey: ['usuarios', filtroRole, filtroStatus, buscaDebounced],
    enabled: Boolean(token),
    queryFn: () =>
      listarUsuarios(token!, {
        busca: buscaDebounced.trim() || undefined,
        role: filtroRole || undefined,
        ativo: filtroAtivoParam,
      }),
  })

  const gestoresDisponiveis = useMemo(
    () =>
      (usuariosQuery.data?.items ?? []).filter(
        (u) => u.ativo && (u.role === 'MANAGER' || u.role === 'ADMIN'),
      ),
    [usuariosQuery.data],
  )

  const criarMutation = useMutation({
    mutationFn: () =>
      criarUsuario(token!, {
        codigo: codigo.trim(),
        nome_completo: nomeCompleto.trim(),
        username: username.trim(),
        senha,
        role,
        gerente_id: gerenteId === '' ? null : Number(gerenteId),
        cargo_funcional: cargoFuncional.trim() || null,
        data_admissao: dataAdmissao || null,
        ativo: true,
      }),
    onSuccess: () => {
      setCodigo('')
      setNomeCompleto('')
      setUsername('')
      setSenha('')
      setRole('AUDITOR')
      setGerenteId('')
      setCargoFuncional('')
      setDataAdmissao('')
      void queryClient.invalidateQueries({ queryKey: ['usuarios'] })
    },
  })

  const editarMutation = useMutation({
    mutationFn: (params: {
      id: number
      body: {
        nome_completo?: string
        username?: string
        role?: Role
        gerente_id?: number | null
        cargo_funcional?: string | null
        data_admissao?: string | null
        ativo?: boolean
        nova_senha?: string
      }
    }) => atualizarUsuario(token!, params.id, params.body),
    onSuccess: () => {
      setEditando(null)
      setEditNovaSenha('')
      void queryClient.invalidateQueries({ queryKey: ['usuarios'] })
    },
  })

  const desativarMutation = useMutation({
    mutationFn: (id: number) => desativarUsuario(token!, id),
    onSuccess: () => {
      setDesativando(null)
      void queryClient.invalidateQueries({ queryKey: ['usuarios'] })
    },
  })

  const abrirEdicao = (alvo: UsuarioOutput) => {
    setEditando(alvo)
    setEditNome(alvo.nome_completo)
    setEditUsername(alvo.username)
    setEditRole(alvo.role)
    setEditGerenteId(alvo.gerente_id ?? '')
    setEditCargoFuncional(alvo.cargo_funcional ?? '')
    setEditDataAdmissao(alvo.data_admissao ?? '')
    setEditNovaSenha('')
  }

  const erroCriar =
    criarMutation.error instanceof ApiError
      ? criarMutation.error.message
      : criarMutation.error
        ? 'Não foi possível cadastrar o colaborador.'
        : null

  const erroEditar =
    editarMutation.error instanceof ApiError
      ? editarMutation.error.message
      : editarMutation.error
        ? 'Não foi possível atualizar o colaborador.'
        : null

  const erroDesativar =
    desativarMutation.error instanceof ApiError
      ? desativarMutation.error.message
      : desativarMutation.error
        ? 'Não foi possível desativar o colaborador.'
        : null

  const itensUsuarios = usuariosQuery.data?.items ?? []

  return (
    <>
      <Typography variant="h5" component="h1" sx={{ mb: 0.75, fontWeight: 700 }}>
        Colaboradores
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3, maxWidth: '85ch' }}>
        Gerencie contas funcionais, perfis de acesso (Administrador, Gestor e Auditor) e vínculos
        hierárquicos de equipe. A desativação preserva o histórico de autoria e trilha de auditoria.
      </Typography>

      {isAdmin && (
        <Paper sx={{ p: 2.5, mb: 3 }}>
          <Typography variant="subtitle2" sx={{ mb: 2, fontWeight: 600 }}>
            Novo colaborador
          </Typography>
          <Box
            component="form"
            onSubmit={(e) => {
              e.preventDefault()
              if (
                codigo.trim() &&
                nomeCompleto.trim() &&
                username.trim() &&
                senha.length >= 8 &&
                !criarMutation.isPending
              ) {
                criarMutation.mutate()
              }
            }}
          >
            <Box
              sx={{
                display: 'grid',
                gridTemplateColumns: {
                  xs: '1fr',
                  sm: 'repeat(2, 1fr)',
                  md: 'repeat(4, 1fr)',
                },
                gap: 2,
                alignItems: 'start',
              }}
            >
              <TextField
                label="Código funcional"
                size="small"
                fullWidth
                required
                value={codigo}
                onChange={(e) => setCodigo(e.target.value)}
              />
              <TextField
                label="Nome completo"
                size="small"
                fullWidth
                required
                value={nomeCompleto}
                onChange={(e) => setNomeCompleto(e.target.value)}
              />
              <TextField
                label="Usuário (login)"
                size="small"
                fullWidth
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
              />
              <TextField
                label="Senha inicial"
                type="password"
                size="small"
                fullWidth
                required
                value={senha}
                onChange={(e) => setSenha(e.target.value)}
              />
              <TextField
                select
                label="Perfil"
                size="small"
                fullWidth
                value={role}
                onChange={(e) => setRole(e.target.value as Role)}
              >
                <MenuItem value="AUDITOR">Auditor</MenuItem>
                <MenuItem value="MANAGER">Gestor</MenuItem>
                <MenuItem value="ADMIN">Administrador</MenuItem>
              </TextField>
              <TextField
                select
                label="Gestor imediato"
                size="small"
                fullWidth
                value={gerenteId}
                onChange={(e) =>
                  setGerenteId(e.target.value === '' ? '' : Number(e.target.value))
                }
              >
                <MenuItem value="">Sem gestor direto</MenuItem>
                {gestoresDisponiveis.map((g) => (
                  <MenuItem key={g.id} value={g.id}>
                    {g.codigo} — {g.nome_completo}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                label="Cargo funcional"
                placeholder="Ex.: Auditor Pleno"
                size="small"
                fullWidth
                value={cargoFuncional}
                onChange={(e) => setCargoFuncional(e.target.value)}
              />
              <TextField
                label="Data de admissão"
                type="date"
                size="small"
                fullWidth
                slotProps={{ inputLabel: { shrink: true } }}
                value={dataAdmissao}
                onChange={(e) => setDataAdmissao(e.target.value)}
              />
            </Box>
            <Box sx={{ mt: 2 }}>
              <Button
                type="submit"
                variant="contained"
                disabled={
                  !codigo.trim() ||
                  !nomeCompleto.trim() ||
                  !username.trim() ||
                  senha.length < 8 ||
                  criarMutation.isPending
                }
                sx={{ height: 40, px: 2.5, whiteSpace: 'nowrap' }}
              >
                {criarMutation.isPending ? 'Salvando…' : 'Cadastrar colaborador'}
              </Button>
            </Box>
          </Box>
          {erroCriar && (
            <Alert severity="error" sx={{ mt: 2 }}>
              {erroCriar}
            </Alert>
          )}
        </Paper>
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
              label="Filtrar perfil"
              size="small"
              sx={{ minWidth: 180 }}
              value={filtroRole}
              onChange={(e) => setFiltroRole(e.target.value as Role | '')}
            >
              <MenuItem value="">Todos os perfis</MenuItem>
              <MenuItem value="ADMIN">Administrador</MenuItem>
              <MenuItem value="MANAGER">Gestor</MenuItem>
              <MenuItem value="AUDITOR">Auditor</MenuItem>
            </TextField>

            <TextField
              select
              label="Status"
              size="small"
              sx={{ minWidth: 150 }}
              value={filtroStatus}
              onChange={(e) => setFiltroStatus(e.target.value as FiltroStatusUsuario)}
            >
              <MenuItem value="TODOS">Todos</MenuItem>
              <MenuItem value="ATIVOS">Ativos</MenuItem>
              <MenuItem value="INATIVOS">Inativos</MenuItem>
            </TextField>

            <TextField
              label="Buscar colaborador"
              size="small"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              sx={{ minWidth: 240, flex: { xs: '1 1 100%', sm: '0 1 280px' } }}
            />
          </Box>

          <Typography
            variant="caption"
            color="text.secondary"
            sx={{ fontVariantNumeric: 'tabular-nums' }}
          >
            {usuariosQuery.data
              ? `${itensUsuarios.length} ${itensUsuarios.length === 1 ? 'colaborador' : 'colaboradores'}`
              : ''}
          </Typography>
        </Box>

        <Divider />

        {usuariosQuery.isLoading ? (
          <Box sx={{ p: 4, display: 'flex', justifyContent: 'center' }}>
            <CircularProgress size={28} />
          </Box>
        ) : (
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell sx={{ width: 130 }}>Código</TableCell>
                  <TableCell>Nome completo</TableCell>
                  <TableCell>Cargo</TableCell>
                  <TableCell>Usuário</TableCell>
                  <TableCell sx={{ width: 150 }}>Perfil</TableCell>
                  <TableCell sx={{ width: 110 }}>Status</TableCell>
                  {isAdmin && (
                    <TableCell align="right" sx={{ width: 190 }}>
                      Ações
                    </TableCell>
                  )}
                </TableRow>
              </TableHead>
              <TableBody>
                {itensUsuarios.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={isAdmin ? 7 : 6} sx={{ py: 3 }}>
                      <Typography variant="body2" color="text.secondary">
                        Nenhum colaborador encontrado para os filtros selecionados.
                      </Typography>
                    </TableCell>
                  </TableRow>
                )}
                {itensUsuarios.map((u) => (
                  <TableRow key={u.id} hover>
                    <TableCell sx={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums' }}>
                      {u.codigo}
                    </TableCell>
                    <TableCell>{u.nome_completo}</TableCell>
                    <TableCell>{u.cargo_funcional?.trim() || '—'}</TableCell>
                    <TableCell sx={{ fontFamily: 'monospace', fontSize: 13 }}>
                      {u.username}
                    </TableCell>
                    <TableCell>{ROTULO_PERFIL[u.role]}</TableCell>
                    <TableCell>
                      <Chip
                        size="small"
                        label={u.ativo ? 'Ativo' : 'Inativo'}
                        color={u.ativo ? 'success' : 'default'}
                        variant="outlined"
                      />
                    </TableCell>
                    {isAdmin && (
                      <TableCell align="right">
                        <Box sx={{ display: 'inline-flex', gap: 1 }}>
                          <Button
                            size="small"
                            variant="outlined"
                            aria-label={`Editar ${u.nome_completo}`}
                            onClick={() => abrirEdicao(u)}
                          >
                            Editar
                          </Button>
                          {u.ativo ? (
                            <Button
                              size="small"
                              color="error"
                              variant="outlined"
                              disabled={u.id === usuarioLogado?.id}
                              aria-label={`Desativar ${u.nome_completo}`}
                              onClick={() => setDesativando(u)}
                            >
                              Desativar
                            </Button>
                          ) : (
                            <Button
                              size="small"
                              color="success"
                              variant="outlined"
                              aria-label={`Reativar ${u.nome_completo}`}
                              disabled={editarMutation.isPending}
                              onClick={() =>
                                editarMutation.mutate({ id: u.id, body: { ativo: true } })
                              }
                            >
                              Reativar
                            </Button>
                          )}
                        </Box>
                      </TableCell>
                    )}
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
        aria-labelledby="dialog-editar-usuario-titulo"
      >
        <DialogTitle id="dialog-editar-usuario-titulo">Editar colaborador</DialogTitle>
        <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: 2 }}>
          <TextField
            label="Nome completo"
            size="small"
            fullWidth
            required
            value={editNome}
            onChange={(e) => setEditNome(e.target.value)}
            sx={{ mt: 1 }}
          />
          <TextField
            label="Usuário (login)"
            size="small"
            fullWidth
            required
            value={editUsername}
            onChange={(e) => setEditUsername(e.target.value)}
          />
          <TextField
            select
            label="Perfil"
            size="small"
            fullWidth
            disabled={editando?.id === usuarioLogado?.id}
            value={editRole}
            onChange={(e) => setEditRole(e.target.value as Role)}
          >
            <MenuItem value="AUDITOR">Auditor</MenuItem>
            <MenuItem value="MANAGER">Gestor</MenuItem>
            <MenuItem value="ADMIN">Administrador</MenuItem>
          </TextField>
          <TextField
            select
            label="Gestor imediato"
            size="small"
            fullWidth
            value={editGerenteId}
            onChange={(e) =>
              setEditGerenteId(e.target.value === '' ? '' : Number(e.target.value))
            }
          >
            <MenuItem value="">Sem gestor direto</MenuItem>
            {gestoresDisponiveis
              .filter((g) => g.id !== editando?.id)
              .map((g) => (
                <MenuItem key={g.id} value={g.id}>
                  {g.codigo} — {g.nome_completo}
                </MenuItem>
              ))}
          </TextField>
          <TextField
            label="Cargo funcional"
            placeholder="Ex.: Auditor Pleno"
            size="small"
            fullWidth
            value={editCargoFuncional}
            onChange={(e) => setEditCargoFuncional(e.target.value)}
          />
          <TextField
            label="Data de admissão"
            type="date"
            size="small"
            fullWidth
            slotProps={{ inputLabel: { shrink: true } }}
            value={editDataAdmissao}
            onChange={(e) => setEditDataAdmissao(e.target.value)}
          />
          <TextField
            label="Redefinir senha (opcional)"
            type="password"
            size="small"
            fullWidth
            value={editNovaSenha}
            onChange={(e) => setEditNovaSenha(e.target.value)}
            helperText="Deixe em branco para manter a senha atual (mín. 8 caracteres com letra e número)."
          />
          {erroEditar && <Alert severity="error">{erroEditar}</Alert>}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditando(null)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={
              !editNome.trim() || !editUsername.trim() || editarMutation.isPending
            }
            onClick={() => {
              if (!editando) return
              editarMutation.mutate({
                id: editando.id,
                body: {
                  nome_completo: editNome.trim(),
                  username: editUsername.trim(),
                  role: editRole,
                  gerente_id: editGerenteId === '' ? null : Number(editGerenteId),
                  cargo_funcional: editCargoFuncional.trim() || null,
                  data_admissao: editDataAdmissao || null,
                  ...(editNovaSenha ? { nova_senha: editNovaSenha } : {}),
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
        aria-labelledby="dialog-desativar-usuario-titulo"
      >
        <DialogTitle id="dialog-desativar-usuario-titulo">Desativar colaborador</DialogTitle>
        <DialogContent>
          <Typography variant="body2">
            Deseja desativar a conta de <strong>{desativando?.nome_completo}</strong> (
            {desativando?.codigo})? O colaborador perderá o acesso ao sistema, mantendo o histórico
            de relatórios e auditorias realizados.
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
