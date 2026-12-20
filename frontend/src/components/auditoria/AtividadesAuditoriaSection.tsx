import CommentOutlined from '@mui/icons-material/CommentOutlined'
import HistoryOutlined from '@mui/icons-material/HistoryOutlined'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import FormControlLabel from '@mui/material/FormControlLabel'
import MenuItem from '@mui/material/MenuItem'
import Paper from '@mui/material/Paper'
import Switch from '@mui/material/Switch'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { memo, useCallback, useState } from 'react'
import { atualizarAtividade } from '../../api/auditorias'
import { ApiError } from '../../api/client'
import type {
  AtividadeAuditoria,
  AtividadeUpdateBody,
  AuditoriaDetalhe,
  Role,
  SituacaoAtividade,
} from '../../types/api'
import { formatarData } from '../../utils/formatacao'
import {
  ROTULO_SITUACAO,
  SITUACOES_AVALIADAS,
  SITUACOES_EXIGEM_PLANO,
  rotuloSituacao,
} from '../../utils/situacaoAtividade'
import { AnotacoesRevisaoDialog } from './AnotacoesRevisaoDialog'
import { HistoricoVisitasDialog } from './HistoricoVisitasDialog'

type Props = {
  token: string
  auditoria: AuditoriaDetalhe
  role?: Role
}

export function AtividadesAuditoriaSection({ token, auditoria, role }: Props) {
  const editavel = auditoria.status === 'EM_ELABORACAO'
  const queryClient = useQueryClient()
  const [atividadeHistorico, setAtividadeHistorico] = useState<{
    id: number
    atividade_desc: string
  } | null>(null)
  const [atividadeRevisao, setAtividadeRevisao] = useState<{
    id: number
    atividade_desc: string
  } | null>(null)

  const mutacao = useMutation({
    mutationFn: ({
      atividadeId,
      body,
    }: {
      atividadeId: number
      body: AtividadeUpdateBody
    }) => atualizarAtividade(token, auditoria.id, atividadeId, body),
    onSuccess: (data) => {
      queryClient.setQueryData(['auditoria', auditoria.id], data)
    },
    onError: () => {
      queryClient.invalidateQueries({ queryKey: ['auditoria', auditoria.id] })
    },
  })

  const { mutate: salvarAtividade } = mutacao

  const handleSalvar = useCallback(
    (atividadeId: number, body: AtividadeUpdateBody) => {
      salvarAtividade({ atividadeId, body })
    },
    [salvarAtividade],
  )

  const handleAbrirHistorico = useCallback((alvo: { id: number; atividade_desc: string }) => {
    setAtividadeHistorico(alvo)
  }, [])

  const handleAbrirRevisao = useCallback((alvo: { id: number; atividade_desc: string }) => {
    setAtividadeRevisao(alvo)
  }, [])

  const salvandoAtividadeId = mutacao.isPending ? mutacao.variables?.atividadeId : null

  const erroMsg =
    mutacao.error instanceof ApiError
      ? mutacao.error.message
      : mutacao.error
        ? 'Falha ao atualizar atividade.'
        : null

  return (
    <Box sx={{ mb: 3 }}>
      <Typography variant="h6" component="h2" sx={{ mb: 1 }}>
        Atividades ({auditoria.atividades.length})
      </Typography>
      <Alert severity="info" sx={{ mb: 2 }}>
        Preencha os campos de execução e defina a situação de cada atividade; não conformidade,
        recomendação e plano de ação são obrigatórios na submissão quando houver ressalva ou
        irregularidade.
      </Alert>
      {erroMsg && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {erroMsg}
        </Alert>
      )}
      {auditoria.atividades.length === 0 ? (
        <Alert severity="info">Nenhuma atividade cadastrada ainda.</Alert>
      ) : (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          {auditoria.atividades.map((at) => (
            <CardAtividadeSiai
              key={at.id}
              atividade={at}
              editavel={editavel}
              salvando={salvandoAtividadeId === at.id}
              onSalvar={handleSalvar}
              onAbrirHistorico={handleAbrirHistorico}
              onAbrirRevisao={handleAbrirRevisao}
            />
          ))}
        </Box>
      )}

      <HistoricoVisitasDialog
        open={Boolean(atividadeHistorico)}
        onClose={() => setAtividadeHistorico(null)}
        token={token}
        auditoriaId={auditoria.id}
        atividade={atividadeHistorico}
      />

      <AnotacoesRevisaoDialog
        open={Boolean(atividadeRevisao)}
        onClose={() => setAtividadeRevisao(null)}
        token={token}
        auditoriaId={auditoria.id}
        statusAuditoria={auditoria.status}
        role={role}
        atividade={atividadeRevisao}
      />
    </Box>
  )
}

const CardAtividadeSiai = memo(function CardAtividadeSiai({
  atividade,
  editavel,
  salvando,
  onSalvar,
  onAbrirHistorico,
  onAbrirRevisao,
}: {
  atividade: AtividadeAuditoria
  editavel: boolean
  salvando: boolean
  onSalvar: (atividadeId: number, body: AtividadeUpdateBody) => void
  onAbrirHistorico: (alvo: { id: number; atividade_desc: string }) => void
  onAbrirRevisao: (alvo: { id: number; atividade_desc: string }) => void
}) {
  const [situacao, setSituacao] = useState<SituacaoAtividade>(atividade.situacao)
  const [situacaoServidor, setSituacaoServidor] = useState<SituacaoAtividade>(atividade.situacao)
  if (situacaoServidor !== atividade.situacao) {
    setSituacaoServidor(atividade.situacao)
    setSituacao(atividade.situacao)
  }

  const [naoRealizada, setNaoRealizada] = useState<boolean>(atividade.nao_realizada_nesta_visita)
  const [naoRealizadaServidor, setNaoRealizadaServidor] = useState<boolean>(
    atividade.nao_realizada_nesta_visita,
  )
  if (naoRealizadaServidor !== atividade.nao_realizada_nesta_visita) {
    setNaoRealizadaServidor(atividade.nao_realizada_nesta_visita)
    setNaoRealizada(atividade.nao_realizada_nesta_visita)
  }
  const [testesRealizados, setTestesRealizados] = useState(atividade.testes_realizados ?? '')
  const [extensaoExames, setExtensaoExames] = useState(atividade.extensao_exames ?? '')
  const [criterioAmostragem, setCriterioAmostragem] = useState(atividade.criterio_amostragem ?? '')
  const [periodoAbrangido, setPeriodoAbrangido] = useState(atividade.periodo_abrangido ?? '')
  const [periodoInicio, setPeriodoInicio] = useState(atividade.periodo_inicio ?? '')
  const [periodoFim, setPeriodoFim] = useState(atividade.periodo_fim ?? '')
  const [horasGastas, setHorasGastas] = useState(
    atividade.horas_gastas != null ? String(atividade.horas_gastas) : '',
  )
  const [observacaoResumo, setObservacaoResumo] = useState(atividade.observacao_resumo ?? '')
  const [naoConformidade, setNaoConformidade] = useState(atividade.nao_conformidade ?? '')
  const [recomendacao, setRecomendacao] = useState(atividade.recomendacao ?? '')
  const [erroValidacao, setErroValidacao] = useState<string | null>(null)

  const exigeNc = SITUACOES_EXIGEM_PLANO.includes(situacao)

  const validarESalvar = () => {
    setErroValidacao(null)
    if (horasGastas.trim() !== '') {
      const horasNum = Number(horasGastas)
      if (!Number.isFinite(horasNum) || horasNum < 0) {
        setErroValidacao('Horas gastas deve ser um número maior ou igual a zero.')
        return
      }
    }
    if (periodoInicio && periodoFim && periodoFim < periodoInicio) {
      setErroValidacao('O período fim não pode ser anterior ao período início.')
      return
    }

    onSalvar(atividade.id, {
      situacao,
      testes_realizados: testesRealizados.trim() || null,
      extensao_exames: extensaoExames.trim() || null,
      criterio_amostragem: criterioAmostragem.trim() || null,
      periodo_abrangido: periodoAbrangido.trim() || null,
      periodo_inicio: periodoInicio || null,
      periodo_fim: periodoFim || null,
      horas_gastas: horasGastas.trim() === '' ? null : Number(horasGastas),
      observacao_resumo: observacaoResumo.trim() || null,
      nao_conformidade: naoConformidade.trim() || null,
      recomendacao: recomendacao.trim() || null,
    })
  }

  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: { sm: 'center' },
          flexDirection: { xs: 'column', sm: 'row' },
          gap: 1.5,
          mb: 2,
        }}
      >
        <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
          {atividade.atividade_desc}
        </Typography>
        <Box sx={{ display: 'flex', gap: 1, alignItems: 'center', flexWrap: 'wrap' }}>
          {atividade.catalogo_atividade_uuid && (
            <Button
              size="small"
              variant="outlined"
              startIcon={<HistoryOutlined />}
              onClick={() =>
                onAbrirHistorico({ id: atividade.id, atividade_desc: atividade.atividade_desc })
              }
              aria-label={`Últimas visitas — ${atividade.atividade_desc}`}
            >
              Últimas visitas
            </Button>
          )}
          <Button
            size="small"
            variant="outlined"
            color={(atividade.anotacoes_abertas_count ?? 0) > 0 ? 'warning' : 'primary'}
            startIcon={<CommentOutlined />}
            onClick={() =>
              onAbrirRevisao({ id: atividade.id, atividade_desc: atividade.atividade_desc })
            }
            aria-label={
              (atividade.anotacoes_abertas_count ?? 0) > 0
                ? `Revisão (${atividade.anotacoes_abertas_count}) — ${atividade.atividade_desc}`
                : `Revisão — ${atividade.atividade_desc}`
            }
            sx={{ fontWeight: 600 }}
          >
            {(atividade.anotacoes_abertas_count ?? 0) > 0
              ? `Revisão (${atividade.anotacoes_abertas_count})`
              : 'Revisão'}
          </Button>
          {editavel && (
            <FormControlLabel
              control={
                <Switch
                  checked={naoRealizada}
                  disabled={salvando || situacao === 'PENDENTE'}
                  onChange={(_, checked) => {
                    setNaoRealizada(checked)
                    onSalvar(atividade.id, { nao_realizada_nesta_visita: checked })
                  }}
                  slotProps={{
                    input: {
                      'aria-label': `Não realizada nesta visita: ${atividade.atividade_desc}`,
                    },
                  }}
                />
              }
              label="Não realizada"
              sx={{ m: 0 }}
            />
          )}
        </Box>
      </Box>

      {!editavel ? (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
          <Typography variant="body2">
            <strong>Situação:</strong>{' '}
            {atividade.nao_realizada_nesta_visita
              ? `Não realizada nesta visita (${rotuloSituacao(atividade.situacao)})`
              : rotuloSituacao(atividade.situacao)}
          </Typography>
          {atividade.periodo_abrangido && (
            <Typography variant="body2">
              <strong>Período abrangido:</strong> {atividade.periodo_abrangido}
            </Typography>
          )}
          {(atividade.periodo_inicio || atividade.periodo_fim) && (
            <Typography variant="body2" sx={{ fontVariantNumeric: 'tabular-nums' }}>
              <strong>Período examinado:</strong>{' '}
              {atividade.periodo_inicio ? formatarData(atividade.periodo_inicio) : '—'} até{' '}
              {atividade.periodo_fim ? formatarData(atividade.periodo_fim) : '—'}
            </Typography>
          )}
          {atividade.horas_gastas != null && atividade.horas_gastas !== '' && (
            <Typography variant="body2" sx={{ fontVariantNumeric: 'tabular-nums' }}>
              <strong>Horas gastas:</strong> {atividade.horas_gastas}h
            </Typography>
          )}
          {atividade.testes_realizados && (
            <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
              <strong>Testes realizados:</strong> {atividade.testes_realizados}
            </Typography>
          )}
          {atividade.extensao_exames && (
            <Typography variant="body2">
              <strong>Extensão dos exames:</strong> {atividade.extensao_exames}
            </Typography>
          )}
          {atividade.criterio_amostragem && (
            <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
              <strong>Critério de amostragem:</strong> {atividade.criterio_amostragem}
            </Typography>
          )}
          {atividade.observacao_resumo && (
            <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
              <strong>Observação / Resumo:</strong> {atividade.observacao_resumo}
            </Typography>
          )}
          {atividade.nao_conformidade && (
            <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
              <strong>Não conformidade:</strong> {atividade.nao_conformidade}
            </Typography>
          )}
          {atividade.recomendacao && (
            <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
              <strong>Recomendação:</strong> {atividade.recomendacao}
            </Typography>
          )}
        </Box>
      ) : (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          {erroValidacao && <Alert severity="error">{erroValidacao}</Alert>}

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', md: 'repeat(3, 1fr)' },
              gap: 2,
            }}
          >
            <TextField
              select
              size="small"
              label="Situação"
              value={situacao}
              disabled={salvando}
              onChange={(e) => {
                const novaSituacao = e.target.value as SituacaoAtividade
                setSituacao(novaSituacao)
                onSalvar(atividade.id, { situacao: novaSituacao })
              }}
              fullWidth
            >
              <MenuItem value="PENDENTE">{ROTULO_SITUACAO.PENDENTE}</MenuItem>
              {SITUACOES_AVALIADAS.map((s) => (
                <MenuItem key={s} value={s}>
                  {ROTULO_SITUACAO[s]}
                </MenuItem>
              ))}
            </TextField>

            <TextField
              size="small"
              label="Período abrangido"
              value={periodoAbrangido}
              onChange={(e) => setPeriodoAbrangido(e.target.value)}
              disabled={salvando}
              fullWidth
            />

            <TextField
              size="small"
              label="Horas gastas"
              type="number"
              value={horasGastas}
              onChange={(e) => setHorasGastas(e.target.value)}
              disabled={salvando}
              slotProps={{ htmlInput: { min: 0, step: '0.25' } }}
              fullWidth
            />
          </Box>

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', md: 'repeat(3, 1fr)' },
              gap: 2,
            }}
          >
            <TextField
              size="small"
              label="Período início"
              type="date"
              value={periodoInicio}
              onChange={(e) => setPeriodoInicio(e.target.value)}
              disabled={salvando}
              slotProps={{ inputLabel: { shrink: true } }}
              fullWidth
            />

            <TextField
              size="small"
              label="Período fim"
              type="date"
              value={periodoFim}
              onChange={(e) => setPeriodoFim(e.target.value)}
              disabled={salvando}
              slotProps={{ inputLabel: { shrink: true } }}
              fullWidth
            />

            <TextField
              size="small"
              label="Extensão dos exames"
              value={extensaoExames}
              onChange={(e) => setExtensaoExames(e.target.value)}
              disabled={salvando}
              fullWidth
            />
          </Box>

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', md: 'repeat(2, 1fr)' },
              gap: 2,
            }}
          >
            <TextField
              size="small"
              label="Testes realizados"
              multiline
              minRows={2}
              value={testesRealizados}
              onChange={(e) => setTestesRealizados(e.target.value)}
              disabled={salvando}
              fullWidth
            />

            <TextField
              size="small"
              label="Critério de amostragem"
              multiline
              minRows={2}
              value={criterioAmostragem}
              onChange={(e) => setCriterioAmostragem(e.target.value)}
              disabled={salvando}
              fullWidth
            />
          </Box>

          <TextField
            size="small"
            label="Observação / Resumo"
            multiline
            minRows={2}
            value={observacaoResumo}
            onChange={(e) => setObservacaoResumo(e.target.value)}
            disabled={salvando}
            fullWidth
          />

          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', md: 'repeat(2, 1fr)' },
              gap: 2,
            }}
          >
            <TextField
              size="small"
              label="Não conformidade"
              multiline
              minRows={2}
              required={exigeNc}
              value={naoConformidade}
              onChange={(e) => setNaoConformidade(e.target.value)}
              disabled={salvando}
              fullWidth
            />

            <TextField
              size="small"
              label="Recomendação"
              multiline
              minRows={2}
              required={exigeNc}
              value={recomendacao}
              onChange={(e) => setRecomendacao(e.target.value)}
              disabled={salvando}
              fullWidth
            />
          </Box>

          <Box>
            <Button
              variant="outlined"
              size="small"
              disabled={salvando}
              onClick={validarESalvar}
            >
              {salvando ? 'Salvando…' : 'Salvar atividade'}
            </Button>
          </Box>
        </Box>
      )}
    </Paper>
  )
})
