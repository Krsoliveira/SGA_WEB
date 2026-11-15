import { alpha } from '@mui/material/styles'
import { tokenColors } from '../theme'
import type { StatusAuditoria } from '../types/api'

const map: Record<StatusAuditoria, { rotulo: string; cor: string; corTexto: string }> = {
  EM_ELABORACAO: { rotulo: 'Em elaboração', cor: tokenColors.infoMain, corTexto: tokenColors.infoDark },
  PENDENTE_REVISAO: { rotulo: 'Pendente de revisão', cor: tokenColors.warningMain, corTexto: tokenColors.warningDark },
  APROVADO: { rotulo: 'Aprovado', cor: tokenColors.successMain, corTexto: tokenColors.successDark },
  CONCLUIDO: { rotulo: 'Concluído', cor: tokenColors.neutralDark, corTexto: tokenColors.neutralDark },
}

export const metaStatusAuditoria = (s: StatusAuditoria) => map[s]
export const fundoBadgeStatus = (s: StatusAuditoria) => alpha(map[s].cor, 0.12)