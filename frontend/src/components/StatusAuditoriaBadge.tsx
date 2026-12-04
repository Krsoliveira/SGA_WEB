import type { StatusAuditoria } from '../types/api'
import { SemanticStatusBadge, type SemanticBadgeTone } from './SemanticStatusBadge'

const STATUS_BADGE_MAP: Record<StatusAuditoria, { rotulo: string; tone: SemanticBadgeTone }> = {
  EM_ELABORACAO: { rotulo: 'Em elaboração', tone: 'info' },
  PENDENTE_REVISAO: { rotulo: 'Pendente de revisão', tone: 'warning' },
  APROVADO: { rotulo: 'Aprovado', tone: 'success' },
  CONCLUIDO: { rotulo: 'Concluído', tone: 'neutral' },
}

export function StatusAuditoriaBadge({ status }: { status: StatusAuditoria }) {
  const { rotulo, tone } = STATUS_BADGE_MAP[status]
  return <SemanticStatusBadge label={rotulo} tone={tone} size="md" />
}
