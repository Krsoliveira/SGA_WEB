import type { SituacaoAtividade } from '../types/api'

export const ROTULO_SITUACAO: Record<SituacaoAtividade, string> = {
  PENDENTE: 'Pendente',
  SEM_IRREGULARIDADES: 'Sem irregularidades',
  SEM_IRREGULARIDADES_COM_RESSALVA: 'Sem irregularidades, com ressalva',
  IRREGULARIDADE_LEVE: 'Irregularidade leve',
  IRREGULARIDADE_GRAVE: 'Irregularidade grave',
  FRAUDE: 'Fraude',
}

export const SITUACOES_AVALIADAS: SituacaoAtividade[] = [
  'SEM_IRREGULARIDADES',
  'SEM_IRREGULARIDADES_COM_RESSALVA',
  'IRREGULARIDADE_LEVE',
  'IRREGULARIDADE_GRAVE',
  'FRAUDE',
]

export const SITUACOES_EXIGEM_PLANO: SituacaoAtividade[] = [
  'SEM_IRREGULARIDADES_COM_RESSALVA',
  'IRREGULARIDADE_LEVE',
  'IRREGULARIDADE_GRAVE',
  'FRAUDE',
]

export const rotuloSituacao = (s: SituacaoAtividade) => ROTULO_SITUACAO[s]

export const rotuloTipoComparativo = (tipo: string) => {
  const map: Record<string, string> = {
    par: 'Mesma atividade na visita anterior',
    lacuna: 'Não avaliada nesta visita',
    nova_atividade: 'Primeira vez nesta unidade',
    indefinido: 'Indefinido',
  }
  return map[tipo] ?? tipo
}