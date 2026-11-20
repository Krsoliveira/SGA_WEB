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