import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Checkbox from '@mui/material/Checkbox'
import CircularProgress from '@mui/material/CircularProgress'
import FormControlLabel from '@mui/material/FormControlLabel'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import {
  incluirAtividadeCatalogo,
  listarCatalogoNaoVinculadoAuditoria,
} from '../../api/auditorias'
import { ApiError } from '../../api/client'
import type { AuditoriaDetalhe } from '../../types/api'

type Props = {
  token: string
  auditoriaId: number
}

export function IncluirAtividadesCatalogoSection({ token, auditoriaId }: Props) {
  const queryClient = useQueryClient()
  const [perpetuar, setPerpetuar] = useState<Record<number, boolean>>({})

  const disponiveis = useQuery({
    queryKey: ['auditoria', auditoriaId, 'catalogo-nao-vinculado'],
    queryFn: () => listarCatalogoNaoVinculadoAuditoria(token, auditoriaId),
  })

  const incluir = useMutation({
    mutationFn: (params: { catalogo_atividade_id: number; perpetuar_na_unidade: boolean }) =>
      incluirAtividadeCatalogo(token, auditoriaId, params),
    onSuccess: (data: AuditoriaDetalhe) => {
      queryClient.setQueryData(['auditoria', auditoriaId], data)
      void queryClient.invalidateQueries({
        queryKey: ['auditoria', auditoriaId, 'catalogo-nao-vinculado'],
      })
    },
  })

  if (disponiveis.isLoading) {
    return <CircularProgress size={28} sx={{ my: 2 }} />
  }

  if (disponiveis.error) {
    return (
      <Alert severity="error" sx={{ my: 2 }}>
        Não foi possível carregar atividades disponíveis do catálogo.
      </Alert>
    )
  }

  const itens = disponiveis.data ?? []
  if (itens.length === 0) {
    return null
  }

  const erroInclusao =
    incluir.error instanceof ApiError
      ? incluir.error.message
      : incluir.error
        ? 'Não foi possível incluir a atividade.'
        : null

  return (
    <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
      <Typography variant="h6" component="h2" sx={{ mb: 0.5 }}>
        Incluir atividades do catálogo
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Estas atividades ainda não fazem parte do pacote padrão da unidade. Escolha incluir só
        neste relatório ou também vincular à unidade para as próximas auditorias.
      </Typography>
      {erroInclusao && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {erroInclusao}
        </Alert>
      )}
      <Stack spacing={2}>
        {itens.map((item) => (
          <Box
            key={item.id}
            sx={{
              display: 'flex',
              flexDirection: { xs: 'column', sm: 'row' },
              alignItems: { sm: 'center' },
              gap: 1,
            }}
          >
            <Box sx={{ flex: 1 }}>
              <Typography variant="subtitle2">{item.titulo}</Typography>
              {item.descricao && (
                <Typography variant="body2" color="text.secondary">
                  {item.descricao}
                </Typography>
              )}
            </Box>
            <FormControlLabel
              control={
                <Checkbox
                  size="small"
                  checked={!!perpetuar[item.id]}
                  onChange={(e) =>
                    setPerpetuar((prev) => ({ ...prev, [item.id]: e.target.checked }))
                  }
                />
              }
              label="Vincular ao pacote da unidade"
            />
            <Button
              size="small"
              variant="outlined"
              disabled={incluir.isPending}
              onClick={() =>
                incluir.mutate({
                  catalogo_atividade_id: item.id,
                  perpetuar_na_unidade: !!perpetuar[item.id],
                })
              }
            >
              Incluir
            </Button>
          </Box>
        ))}
      </Stack>
    </Paper>
  )
}