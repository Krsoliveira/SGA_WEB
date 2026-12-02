import AccountTreeOutlinedIcon from '@mui/icons-material/AccountTreeOutlined'
import AssessmentOutlinedIcon from '@mui/icons-material/AssessmentOutlined'
import CalendarMonthOutlinedIcon from '@mui/icons-material/CalendarMonthOutlined'
import CategoryOutlinedIcon from '@mui/icons-material/CategoryOutlined'
import PendingActionsOutlinedIcon from '@mui/icons-material/PendingActionsOutlined'
import PeopleOutlinedIcon from '@mui/icons-material/PeopleOutlined'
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

const PAPEIS_GESTOR: Role[] = ['ADMIN', 'MANAGER']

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
      {
        rotulo: 'Pendências e Recuperações',
        para: '/gestao/pendencias',
        icone: PendingActionsOutlinedIcon,
        prefixoAtivo: '/gestao/pendencias',
      },
      {
        rotulo: 'Planejamento e Cronograma',
        para: '/gestao/planejamento',
        icone: CalendarMonthOutlinedIcon,
        prefixoAtivo: '/gestao/planejamento',
      },
    ],
  },
  {
    titulo: 'Cadastros',
    itens: [
      {
        rotulo: 'Atividades padrão',
        para: '/admin/catalogo-atividades',
        icone: CategoryOutlinedIcon,
        prefixoAtivo: '/admin/catalogo-atividades',
        papeis: PAPEIS_GESTOR,
      },
      {
        rotulo: 'Tipos de negócio',
        para: '/admin/tipos-negocio',
        icone: AccountTreeOutlinedIcon,
        prefixoAtivo: '/admin/tipos-negocio',
        papeis: PAPEIS_GESTOR,
      },
      {
        rotulo: 'Unidades (filiais)',
        para: '/admin/filiais',
        icone: StoreOutlinedIcon,
        prefixoAtivo: '/admin/filiais',
        papeis: PAPEIS_GESTOR,
      },
      {
        rotulo: 'Categorias',
        para: '/admin/categorias',
        icone: TopicOutlinedIcon,
        prefixoAtivo: '/admin/categorias',
        papeis: PAPEIS_GESTOR,
      },
      {
        rotulo: 'Colaboradores',
        para: '/admin/usuarios',
        icone: PeopleOutlinedIcon,
        prefixoAtivo: '/admin/usuarios',
        papeis: PAPEIS_GESTOR,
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