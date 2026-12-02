import PictureAsPdfOutlinedIcon from '@mui/icons-material/PictureAsPdfOutlined'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import CircularProgress from '@mui/material/CircularProgress'
import Paper from '@mui/material/Paper'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link as RouterLink, useParams } from 'react-router-dom'
import { baixarPdfAuditoria, obterAuditoria } from '../api/auditorias'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/useAuth'
import { AppShell } from '../components/AppShell'
import { AnexosAuditoriaSection } from '../components/auditoria/AnexosAuditoriaSection'
import { AtividadesAuditoriaSection } from '../components/auditoria/AtividadesAuditoriaSection'
import { CapaEquipeSection } from '../components/auditoria/CapaEquipeSection'
import { IncluirAtividadesCatalogoSection } from '../components/auditoria/IncluirAtividadesCatalogoSection'
import { NovaAtividadeForm } from '../components/auditoria/NovaAtividadeForm'
import { ComparativoVisitaSection } from '../components/auditoria/ComparativoVisitaSection'
import { PendenciasRecuperacoesAuditoriaSection } from '../components/auditoria/PendenciasRecuperacoesAuditoriaSection'
import { PlanoAcaoSection } from '../components/auditoria/PlanoAcaoSection'
import { WorkflowAuditoriaSection } from '../components/auditoria/WorkflowAuditoriaSection'
import { StatusAuditoriaBadge } from '../components/StatusAuditoriaBadge'
import { salvarBlobComoArquivo } from '../utils/download'
import { formatarData, formatarNota } from '../utils/formatacao'

export function AuditoriaDetalhePage() {
  const { id } = useParams()
  const auditoriaId = Number(id)
  const idInvalido = !Number.isFinite(auditoriaId) || auditoriaId <= 0
  const { token, usuario } = useAuth()
  const [baixandoPdf, setBaixandoPdf] = useState(false)
  const [erroPdf, setErroPdf] = useState<string | null>(null)

  const detalhe = useQuery({
    queryKey: ['auditoria', auditoriaId],
    queryFn: () => obterAuditoria(token!, auditoriaId),
    enabled: !!token && !idInvalido,
  })

  if (idInvalido) {
    return (
      <AppShell>
        <Alert severity="warning">Identificador de auditoria inválido.</Alert>
        <Button component={RouterLink} to="/" sx={{ mt: 2 }}>
          Voltar ao painel
        </Button>
      </AppShell>
    )
  }

  if (detalhe.isLoading) {
    return (
      <Box sx={{ display: 'grid', placeItems: 'center', minHeight: '50vh' }}>
        <CircularProgress />
      </Box>
    )
  }

  if (detalhe.error || !detalhe.data) {
    return (
      <AppShell>
        <Alert severity="error">Não foi possível carregar esta auditoria.</Alert>
        <Button component={RouterLink} to="/" sx={{ mt: 2 }}>
          Voltar ao painel
        </Button>
      </AppShell>
    )
  }

  const a = detalhe.data

  async function aoBaixarPdf() {
    if (!token) return
    setErroPdf(null)
    setBaixandoPdf(true)
    try {
      const blob = await baixarPdfAuditoria(token, a.id)
      salvarBlobComoArquivo(blob, `Relatorio-${a.codigo_relatorio}.pdf`)
    } catch (err) {
      const msg =
        err instanceof ApiError && err.message ? err.message : 'Falha ao gerar o PDF executivo.'
      setErroPdf(msg)
    } finally {
      setBaixandoPdf(false)
    }
  }

  return (
    <AppShell>
      <Button component={RouterLink} to="/" size="small" sx={{ mb: 2 }}>
        ← Voltar ao painel
      </Button>
      <Box
        sx={{
          display: 'flex',
          flexDirection: { xs: 'column', sm: 'row' },
          gap: 2,
          alignItems: { sm: 'center' },
          mb: 3,
        }}
      >
        <Typography variant="h4" component="h1" sx={{ flex: 1 }}>
          Relatório {a.codigo_relatorio}
        </Typography>
        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', alignItems: 'center' }}>
          <Button
            variant="outlined"
            size="small"
            startIcon={<PictureAsPdfOutlinedIcon />}
            disabled={baixandoPdf || !token}
            onClick={() => void aoBaixarPdf()}
          >
            {baixandoPdf ? 'Gerando PDF...' : 'Baixar PDF Executivo'}
          </Button>
          {a.nota_final != null && (
            <Chip
              label={`Nota ${formatarNota(a.nota_final)}`}
              color="primary"
              variant="outlined"
              sx={{ fontVariantNumeric: 'tabular-nums', fontWeight: 700 }}
            />
          )}
          <StatusAuditoriaBadge status={a.status} />
        </Box>
      </Box>
      {erroPdf && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErroPdf(null)}>
          {erroPdf}
        </Alert>
      )}
      <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
        <Typography variant="body2" color="text.secondary">
          Filial: {a.filial_nome} · Categoria: {a.categoria_nome}
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Responsável: {a.realizado_por_nome} · Início: {formatarData(a.data_inicio)}
        </Typography>
        {a.contexto_apresentacao && (
          <Typography variant="body2" sx={{ mt: 1 }}>
            Contexto da apresentação: {a.contexto_apresentacao}
          </Typography>
        )}
        {a.notas_revisao && (
          <Typography variant="body2" sx={{ mt: 1 }}>
            Notas da revisão: {a.notas_revisao}
          </Typography>
        )}
      </Paper>

      {token && usuario && (
        <CapaEquipeSection token={token} auditoria={a} role={usuario.role} />
      )}
      {token && usuario && (
        <WorkflowAuditoriaSection
          token={token}
          auditoria={a}
          role={usuario.role}
          usuarioId={usuario.id}
        />
      )}
      {token && <ComparativoVisitaSection token={token} auditoriaId={auditoriaId} />}
      {a.status === 'EM_ELABORACAO' && token && (
        <IncluirAtividadesCatalogoSection token={token} auditoriaId={a.id} />
      )}
      <AtividadesAuditoriaSection token={token!} auditoria={a} role={usuario?.role} />
      {a.status === 'EM_ELABORACAO' && token && (
        <NovaAtividadeForm token={token} auditoriaId={a.id} />
      )}
      <PlanoAcaoSection token={token!} auditoria={a} />
      {token && <PendenciasRecuperacoesAuditoriaSection token={token} auditoria={a} />}
      {token && <AnexosAuditoriaSection token={token} auditoria={a} />}
    </AppShell>
  )
}