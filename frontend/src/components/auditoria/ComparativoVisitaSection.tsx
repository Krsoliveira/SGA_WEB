import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Chip from '@mui/material/Chip'
import Paper from '@mui/material/Paper'
import Skeleton from '@mui/material/Skeleton'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import { obterComparativoVisita } from '../../api/auditorias'
import { rotuloSituacao, rotuloTipoComparativo } from '../../utils/situacaoAtividade'

type Props = {
  token: string
  auditoriaId: number
}

export function ComparativoVisitaSection({ token, auditoriaId }: Props) {
  const comparativo = useQuery({
    queryKey: ['comparativo-visita', auditoriaId],
    queryFn: () => obterComparativoVisita(token, auditoriaId),
  })

  if (comparativo.isLoading) {
    return <Skeleton variant="rounded" height={120} />
  }

  if (comparativo.error) {
    return <Alert severity="warning">Não foi possível carregar o comparativo com a visita anterior.</Alert>
  }

  const dados = comparativo.data
  if (!dados) return null

  return (
    <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
      <Typography variant="h6" component="h2" sx={{ mb: 1 }}>
        Comparativo com a visita anterior
      </Typography>
      {dados.auditoria_anterior_codigo ? (
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          Referência: relatório {dados.auditoria_anterior_codigo}
        </Typography>
      ) : (
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          Não há relatório concluído anterior nesta unidade.
        </Typography>
      )}
      {dados.itens.length === 0 ? (
        <Typography variant="body2">Nenhuma atividade de catálogo para comparar.</Typography>
      ) : (
        <Box sx={{ overflowX: 'auto' }}>
          <Table size="small" aria-label="Comparativo por atividade">
            <TableHead>
              <TableRow>
                <TableCell>Tipo</TableCell>
                <TableCell>Situação anterior</TableCell>
                <TableCell>Situação atual</TableCell>
                <TableCell align="center">Reincidência</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {dados.itens.map((item) => (
                <TableRow key={item.catalogo_uuid}>
                  <TableCell>{rotuloTipoComparativo(item.tipo)}</TableCell>
                  <TableCell>
                    {item.situacao_anterior ? rotuloSituacao(item.situacao_anterior) : '—'}
                  </TableCell>
                  <TableCell>
                    {item.nao_realizada_nesta_visita
                      ? 'Não realizada nesta visita'
                      : item.situacao_atual
                        ? rotuloSituacao(item.situacao_atual)
                        : '—'}
                  </TableCell>
                  <TableCell align="center">
                    {item.reincidencia ? (
                      <Chip label="Sim" size="small" color="error" variant="outlined" />
                    ) : (
                      'Não'
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Box>
      )}
    </Paper>
  )
}