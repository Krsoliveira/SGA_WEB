import AccountTreeOutlinedIcon from '@mui/icons-material/AccountTreeOutlined'
import AssessmentOutlinedIcon from '@mui/icons-material/AssessmentOutlined'
import CategoryOutlinedIcon from '@mui/icons-material/CategoryOutlined'
import StoreOutlinedIcon from '@mui/icons-material/StoreOutlined'
import TopicOutlinedIcon from '@mui/icons-material/TopicOutlined'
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
        rotulo: 'Unidades (filiais)',
        para: '/admin/filiais',
        icone: StoreOutlinedIcon,
        prefixoAtivo: '/admin/filiais',
        papeis: ['ADMIN'],
      },
      {
        rotulo: 'Categorias',
        para: '/admin/categorias',
        icone: TopicOutlinedIcon,
        prefixoAtivo: '/admin/categorias',
        papeis: ['ADMIN'],
      },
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