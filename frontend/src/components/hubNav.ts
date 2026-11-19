import AccountTreeOutlinedIcon from '@mui/icons-material/AccountTreeOutlined'
import AssessmentOutlinedIcon from '@mui/icons-material/AssessmentOutlined'
import CategoryOutlinedIcon from '@mui/icons-material/CategoryOutlined'
import type { SvgIconComponent } from '@mui/icons-material'
import type { Role } from '../types/api'

export type HubNavItem = {
  rotulo: string
  para: string
  icone: SvgIconComponent
  prefixoAtivo: string
  papeis?: Role[]
}

export const HUB_NAV_SECOES: { titulo: string; itens: HubNavItem[] }[] = [
  {
    titulo: 'Operação',
    itens: [
      {
        rotulo: 'Auditorias',
        para: '/',
        icone: AssessmentOutlinedIcon,
        prefixoAtivo: '/auditorias',
      },
    ],
  },
  {
    titulo: 'Cadastros',
    itens: [
      {
        rotulo: 'Tipos de negócio',
        para: '/admin/tipos-negocio',
        icone: AccountTreeOutlinedIcon,
        prefixoAtivo: '/admin/tipos-negocio',
        papeis: ['ADMIN'],
      },
      {
        rotulo: 'Catálogo padrão',
        para: '/admin/catalogo-atividades',
        icone: CategoryOutlinedIcon,
        prefixoAtivo: '/admin/catalogo-atividades',
        papeis: ['ADMIN'],
      },
    ],
  },
]

export function itemAtivo(pathname: string, item: HubNavItem) {
  if (item.para === '/') {
    return pathname === '/' || pathname.startsWith('/auditorias/')
  }
  return pathname.startsWith(item.prefixoAtivo)
}