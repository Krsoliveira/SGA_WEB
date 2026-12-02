const loc = 'pt-BR'
export const formatarData = (iso: string) =>
  new Intl.DateTimeFormat(loc, { day: '2-digit', month: '2-digit', year: 'numeric', timeZone: 'UTC' }).format(
    new Date(iso),
  )
export const formatarInteiro = (n: number) => new Intl.NumberFormat(loc).format(n)

export const formatarNota = (valor: string | number) =>
  new Intl.NumberFormat(loc, { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(
    typeof valor === 'string' ? Number(valor) : valor,
  )

export const formatarMoedaBrl = (valor: string | number): string => {
  const numero = typeof valor === 'string' ? Number(valor) : valor
  return new Intl.NumberFormat(loc, {
    style: 'currency',
    currency: 'BRL',
  }).format(Number.isFinite(numero) ? numero : 0)
}

export const formatarPercentual = (valor: string | number): string => {
  const numero = typeof valor === 'string' ? Number(valor) : valor
  const formatado = new Intl.NumberFormat(loc, {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  }).format(Number.isFinite(numero) ? numero : 0)
  return `${formatado}%`
}

const BYTES_POR_KB = 1024
const BYTES_POR_MB = 1024 * 1024

export const formatarTamanhoArquivo = (bytes: number): string => {
  if (bytes >= BYTES_POR_MB) {
    const mb = new Intl.NumberFormat(loc, {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(bytes / BYTES_POR_MB)
    return `${mb} MB`
  }
  const kb = new Intl.NumberFormat(loc, {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  }).format(Math.max(bytes, 0) / BYTES_POR_KB)
  return `${kb} KB`
}