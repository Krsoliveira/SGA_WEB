import Alert from '@mui/material/Alert'
import Autocomplete from '@mui/material/Autocomplete'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import Paper from '@mui/material/Paper'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import { atualizarAuditoria } from '../../api/auditorias'
import { ApiError } from '../../api/client'
import { listarUsuarios } from '../../api/usuarios'
import type {
  AuditoriaDetalhe,
  ColaboradorEquipeOutput,
  Role,
} from '../../types/api'

type Props = {
  token: string
  auditoria: AuditoriaDetalhe
  role?: Role
}

function rotuloColaborador(c: Pick<ColaboradorEquipeOutput, 'nome_completo' | 'cargo_funcional'>) {
  return c.cargo_funcional ? `${c.nome_completo} (${c.cargo_funcional})` : c.nome_completo
}

export function CapaEquipeSection({ token, auditoria, role }: Props) {
  const editavel = auditoria.status === 'EM_ELABORACAO'
  const podeGerenciarEquipe = editavel && (role === 'ADMIN' || role === 'MANAGER')
  const queryClient = useQueryClient()

  const [textoIntrodutorio, setTextoIntrodutorio] = useState(auditoria.texto_introdutorio ?? '')
  const [sugestoesOrientacoes, setSugestoesOrientacoes] = useState(
    auditoria.sugestoes_orientacoes ?? '',
  )
  const [equipeSelecionadaIds, setEquipeSelecionadaIds] = useState<number[]>(() =>
    (auditoria.equipe_participante ?? []).map((c) => c.id),
  )
  const [salvoComSucesso, setSalvoComSucesso] = useState(false)

  const usuariosAtivos = useQuery({
    queryKey: ['usuarios', 'ativos-equipe'],
    queryFn: () => listarUsuarios(token, { ativo: true, page: 1, size: 100 }),
    enabled: podeGerenciarEquipe,
    staleTime: 5 * 60_000,
  })

  const opcoesColaboradores = useMemo<ColaboradorEquipeOutput[]>(() => {
    const mapa = new Map<number, ColaboradorEquipeOutput>()
    for (const c of auditoria.equipe_participante ?? []) {
      mapa.set(c.id, c)
    }
    for (const u of usuariosAtivos.data?.items ?? []) {
      mapa.set(u.id, {
        id: u.id,
        codigo: u.codigo,
        nome_completo: u.nome_completo,
        cargo_funcional: u.cargo_funcional ?? null,
      })
    }
    return Array.from(mapa.values())
  }, [auditoria.equipe_participante, usuariosAtivos.data?.items])

  const colaboradoresSelecionados = useMemo(
    () =>
      equipeSelecionadaIds
        .map((id) => opcoesColaboradores.find((c) => c.id === id))
        .filter((c): c is ColaboradorEquipeOutput => Boolean(c)),
    [equipeSelecionadaIds, opcoesColaboradores],
  )

  const mutacao = useMutation({
    mutationFn: () =>
      atualizarAuditoria(token, auditoria.id, {
        texto_introdutorio: textoIntrodutorio.trim() || null,
        sugestoes_orientacoes: sugestoesOrientacoes.trim() || null,
        ...(podeGerenciarEquipe ? { equipe_participante_ids: equipeSelecionadaIds } : {}),
      }),
    onSuccess: (data) => {
      queryClient.setQueryData(['auditoria', auditoria.id], data)
      setTextoIntrodutorio(data.texto_introdutorio ?? '')
      setSugestoesOrientacoes(data.sugestoes_orientacoes ?? '')
      setEquipeSelecionadaIds((data.equipe_participante ?? []).map((c) => c.id))
      setSalvoComSucesso(true)
    },
  })

  const erroMsg =
    mutacao.error instanceof ApiError
      ? mutacao.error.message
      : mutacao.error
        ? 'Não foi possível salvar os dados de capa e equipe.'
        : null

  const equipeAtual = auditoria.equipe_participante ?? []

  return (
    <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
      <Typography variant="h6" component="h2" sx={{ mb: 2 }}>
        Capa e Equipe Participante
      </Typography>

      {erroMsg && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {erroMsg}
        </Alert>
      )}
      {salvoComSucesso && !erroMsg && (
        <Alert severity="success" sx={{ mb: 2 }}>
          Dados de capa e equipe salvos com sucesso.
        </Alert>
      )}

      {editavel ? (
        <Box
          component="form"
          sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}
          onSubmit={(e) => {
            e.preventDefault()
            setSalvoComSucesso(false)
            mutacao.mutate()
          }}
        >
          <TextField
            label="Texto introdutório (capa do relatório)"
            multiline
            minRows={3}
            size="small"
            fullWidth
            value={textoIntrodutorio}
            onChange={(e) => {
              setSalvoComSucesso(false)
              setTextoIntrodutorio(e.target.value)
            }}
            disabled={mutacao.isPending}
          />
          <TextField
            label="Sugestões e orientações"
            multiline
            minRows={3}
            size="small"
            fullWidth
            value={sugestoesOrientacoes}
            onChange={(e) => {
              setSalvoComSucesso(false)
              setSugestoesOrientacoes(e.target.value)
            }}
            disabled={mutacao.isPending}
          />

          <Box>
            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
              Equipe participante
            </Typography>
            <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mb: podeGerenciarEquipe ? 1.5 : 0 }}>
              {colaboradoresSelecionados.length === 0 ? (
                <Typography variant="body2" color="text.secondary">
                  Nenhum participante adicional vinculado.
                </Typography>
              ) : (
                colaboradoresSelecionados.map((c) => (
                  <Chip
                    key={c.id}
                    label={rotuloColaborador(c)}
                    size="small"
                    variant="outlined"
                    color="primary"
                    onDelete={
                      podeGerenciarEquipe && !mutacao.isPending
                        ? () => {
                            setSalvoComSucesso(false)
                            setEquipeSelecionadaIds((prev) => prev.filter((id) => id !== c.id))
                          }
                        : undefined
                    }
                  />
                ))
              )}
            </Box>

            {podeGerenciarEquipe && (
              <>
                {usuariosAtivos.error && (
                  <Alert severity="warning" sx={{ mb: 1 }}>
                    Não foi possível carregar a lista de usuários ativos para seleção da equipe.
                  </Alert>
                )}
                <Autocomplete
                  multiple
                  size="small"
                  options={opcoesColaboradores}
                  value={colaboradoresSelecionados}
                  loading={usuariosAtivos.isLoading}
                  disabled={mutacao.isPending}
                  isOptionEqualToValue={(option, value) => option.id === value.id}
                  getOptionLabel={(option) => rotuloColaborador(option)}
                  onChange={(_, novaLista) => {
                    setSalvoComSucesso(false)
                    setEquipeSelecionadaIds(novaLista.map((c) => c.id))
                  }}
                  renderValue={() => null}
                  renderInput={(params) => (
                    <TextField
                      {...params}
                      label="Gerenciar equipe participante"
                      placeholder="Selecione colaboradores ativos"
                    />
                  )}
                />
              </>
            )}
          </Box>

          <Box>
            <Button type="submit" variant="contained" size="small" disabled={mutacao.isPending}>
              {mutacao.isPending ? 'Salvando…' : 'Salvar capa e equipe'}
            </Button>
          </Box>
        </Box>
      ) : (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
          <Box>
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              Texto introdutório (capa do relatório)
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ whiteSpace: 'pre-wrap' }}>
              {auditoria.texto_introdutorio || 'Não informado.'}
            </Typography>
          </Box>
          <Box>
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              Sugestões e orientações
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ whiteSpace: 'pre-wrap' }}>
              {auditoria.sugestoes_orientacoes || 'Não informado.'}
            </Typography>
          </Box>
          <Box>
            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
              Equipe participante
            </Typography>
            <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
              {equipeAtual.length === 0 ? (
                <Typography variant="body2" color="text.secondary">
                  Nenhum participante adicional vinculado.
                </Typography>
              ) : (
                equipeAtual.map((c) => (
                  <Chip
                    key={c.id}
                    label={rotuloColaborador(c)}
                    size="small"
                    variant="outlined"
                    color="primary"
                  />
                ))
              )}
            </Box>
          </Box>
        </Box>
      )}
    </Paper>
  )
}
