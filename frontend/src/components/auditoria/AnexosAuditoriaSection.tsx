import DeleteOutlineIcon from '@mui/icons-material/DeleteOutlined'
import DownloadOutlinedIcon from '@mui/icons-material/DownloadOutlined'
import UploadFileOutlinedIcon from '@mui/icons-material/UploadFileOutlined'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Divider from '@mui/material/Divider'
import IconButton from '@mui/material/IconButton'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { type ChangeEvent, useRef, useState } from 'react'
import {
  baixarAnexoAuditoria,
  enviarAnexoAuditoria,
  removerAnexoAuditoria,
} from '../../api/auditorias'
import { ApiError } from '../../api/client'
import type { AnexoAuditoria, AuditoriaDetalhe } from '../../types/api'
import { salvarBlobComoArquivo } from '../../utils/download'
import { formatarData, formatarTamanhoArquivo } from '../../utils/formatacao'

const LIMITE_BYTES_ANEXO = 10 * 1024 * 1024
const EXTENSOES_ACEITAS = '.pdf,.png,.jpg,.jpeg,.webp,.xlsx,.docx'

interface Props {
  token: string
  auditoria: AuditoriaDetalhe
}

function extrairMensagemErro(err: unknown, padrao: string): string {
  if (err instanceof ApiError && err.message) {
    return err.message
  }
  return padrao
}

export function AnexosAuditoriaSection({ token, auditoria }: Props) {
  const queryClient = useQueryClient()
  const inputRef = useRef<HTMLInputElement | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [sucesso, setSucesso] = useState<string | null>(null)
  const [baixandoId, setBaixandoId] = useState<number | null>(null)
  const [anexoParaRemover, setAnexoParaRemover] = useState<AnexoAuditoria | null>(null)

  const podeEditar = auditoria.status === 'EM_ELABORACAO'

  const uploadMutation = useMutation({
    mutationFn: (arquivo: File) => enviarAnexoAuditoria(token, auditoria.id, arquivo),
    onSuccess: async (novo) => {
      setErro(null)
      setSucesso(`Evidência "${novo.nome_original}" anexada com sucesso.`)
      await queryClient.invalidateQueries({ queryKey: ['auditoria', auditoria.id] })
    },
    onError: (err) => {
      setSucesso(null)
      setErro(extrairMensagemErro(err, 'Falha ao enviar a evidência.'))
    },
  })

  const removerMutation = useMutation({
    mutationFn: (anexoId: number) => removerAnexoAuditoria(token, auditoria.id, anexoId),
    onSuccess: async () => {
      const nome = anexoParaRemover?.nome_original ?? 'Evidência'
      setAnexoParaRemover(null)
      setErro(null)
      setSucesso(`Evidência "${nome}" removida.`)
      await queryClient.invalidateQueries({ queryKey: ['auditoria', auditoria.id] })
    },
    onError: (err) => {
      setSucesso(null)
      setErro(extrairMensagemErro(err, 'Falha ao remover a evidência.'))
    },
  })

  function aoSelecionarArquivo(ev: ChangeEvent<HTMLInputElement>) {
    const arquivo = ev.target.files?.[0]
    ev.target.value = ''
    if (!arquivo) return
    if (arquivo.size > LIMITE_BYTES_ANEXO) {
      setSucesso(null)
      setErro('O arquivo ultrapassa o limite máximo de 10 MB.')
      return
    }
    setErro(null)
    setSucesso(null)
    uploadMutation.mutate(arquivo)
  }

  async function aoBaixar(anexo: AnexoAuditoria) {
    setErro(null)
    setBaixandoId(anexo.id)
    try {
      const blob = await baixarAnexoAuditoria(token, auditoria.id, anexo.id)
      salvarBlobComoArquivo(blob, anexo.nome_original)
    } catch (err) {
      setErro(extrairMensagemErro(err, 'Não foi possível baixar a evidência.'))
    } finally {
      setBaixandoId(null)
    }
  }

  return (
    <Paper variant="outlined" sx={{ p: 2.5, mb: 3 }}>
      <Box
        sx={{
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 1.5,
          mb: 2,
        }}
      >
        <Box>
          <Typography variant="h6" component="h2">
            Evidências e Anexos ({auditoria.anexos.length})
          </Typography>
          <Typography variant="caption" color="text.secondary">
            PDF, PNG, JPEG, WEBP, XLSX ou DOCX (máximo 10 MB por arquivo)
          </Typography>
        </Box>
        {podeEditar && (
          <>
            <input
              ref={inputRef}
              type="file"
              accept={EXTENSOES_ACEITAS}
              hidden
              aria-label="Selecionar arquivo de evidência"
              onChange={aoSelecionarArquivo}
            />
            <Button
              variant="outlined"
              size="small"
              startIcon={<UploadFileOutlinedIcon />}
              disabled={uploadMutation.isPending}
              onClick={() => inputRef.current?.click()}
            >
              {uploadMutation.isPending ? 'Enviando...' : 'Anexar evidência'}
            </Button>
          </>
        )}
      </Box>

      {erro && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErro(null)}>
          {erro}
        </Alert>
      )}
      {sucesso && (
        <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSucesso(null)}>
          {sucesso}
        </Alert>
      )}

      {auditoria.anexos.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          Nenhuma evidência anexada a esta auditoria.
        </Typography>
      ) : (
        <Stack divider={<Divider flexItem />} spacing={1}>
          {auditoria.anexos.map((anexo) => (
            <Box
              key={anexo.id}
              sx={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                gap: 2,
                py: 0.75,
              }}
            >
              <Box sx={{ minWidth: 0, flex: 1 }}>
                <Typography variant="body2" sx={{ fontWeight: 600 }} noWrap title={anexo.nome_original}>
                  {anexo.nome_original}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {anexo.content_type} · {formatarTamanhoArquivo(anexo.tamanho_bytes)} ·{' '}
                  {formatarData(anexo.criado_em)}
                </Typography>
              </Box>
              <Box sx={{ display: 'flex', gap: 0.5 }}>
                <Tooltip title="Baixar evidência">
                  <span>
                    <IconButton
                      size="small"
                      aria-label={`Baixar evidência ${anexo.nome_original}`}
                      disabled={baixandoId === anexo.id}
                      onClick={() => void aoBaixar(anexo)}
                    >
                      <DownloadOutlinedIcon fontSize="small" />
                    </IconButton>
                  </span>
                </Tooltip>
                {podeEditar && (
                  <Tooltip title="Remover evidência">
                    <IconButton
                      size="small"
                      color="error"
                      aria-label={`Remover evidência ${anexo.nome_original}`}
                      onClick={() => setAnexoParaRemover(anexo)}
                    >
                      <DeleteOutlineIcon fontSize="small" />
                    </IconButton>
                  </Tooltip>
                )}
              </Box>
            </Box>
          ))}
        </Stack>
      )}

      <Dialog
        open={Boolean(anexoParaRemover)}
        onClose={() => {
          if (!removerMutation.isPending) setAnexoParaRemover(null)
        }}
        maxWidth="xs"
        fullWidth
      >
        <DialogTitle>Remover evidência</DialogTitle>
        <DialogContent>
          <Typography variant="body2">
            Confirma a remoção permanente de <strong>{anexoParaRemover?.nome_original}</strong>?
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button disabled={removerMutation.isPending} onClick={() => setAnexoParaRemover(null)}>
            Cancelar
          </Button>
          <Button
            color="error"
            variant="contained"
            disabled={removerMutation.isPending}
            onClick={() => {
              if (anexoParaRemover) removerMutation.mutate(anexoParaRemover.id)
            }}
          >
            {removerMutation.isPending ? 'Removendo...' : 'Confirmar remoção'}
          </Button>
        </DialogActions>
      </Dialog>
    </Paper>
  )
}
