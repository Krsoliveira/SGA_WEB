import { ThemeProvider } from '@mui/material/styles'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/useAuth'
import { theme } from '../theme'
import { LoginPage } from './LoginPage'

vi.mock('../auth/useAuth', () => ({
  useAuth: vi.fn(),
}))

const mockUseAuth = vi.mocked(useAuth)

function renderLogin() {
  return render(
    <ThemeProvider theme={theme}>
      <MemoryRouter initialEntries={['/login']}>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<div>Dashboard</div>} />
        </Routes>
      </MemoryRouter>
    </ThemeProvider>,
  )
}

describe('LoginPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renderiza o formulário de login e alterna visibilidade da senha', async () => {
    const user = userEvent.setup()
    mockUseAuth.mockReturnValue({
      token: null,
      usuario: null,
      carregando: false,
      login: vi.fn(),
      logout: vi.fn(),
    })

    renderLogin()

    expect(screen.getByRole('heading', { name: 'Entrar no SGA' })).toBeInTheDocument()
    expect(
      screen.getByText('Governança, conformidade e rastreabilidade operacional'),
    ).toBeInTheDocument()

    const campoSenha = screen.getByLabelText('Senha') as HTMLInputElement
    expect(campoSenha.type).toBe('password')

    await user.click(screen.getByRole('button', { name: 'Mostrar senha' }))
    expect(campoSenha.type).toBe('text')

    await user.click(screen.getByRole('button', { name: 'Ocultar senha' }))
    expect(campoSenha.type).toBe('password')
  })

  it('envia credenciais aparadas ao submeter o formulário', async () => {
    const user = userEvent.setup()
    const login = vi.fn().mockResolvedValue(undefined)
    mockUseAuth.mockReturnValue({
      token: null,
      usuario: null,
      carregando: false,
      login,
      logout: vi.fn(),
    })

    renderLogin()

    await user.type(screen.getByLabelText('Código ou usuário'), '  AUD001  ')
    await user.type(screen.getByLabelText('Senha'), 'segredo123')
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    await waitFor(() => {
      expect(login).toHaveBeenCalledWith('AUD001', 'segredo123')
    })
  })

  it('exibe erro da API sem apagar os campos digitados', async () => {
    const user = userEvent.setup()
    const login = vi.fn().mockRejectedValue(
      new ApiError(401, { detail: 'Credenciais inválidas.' }),
    )
    mockUseAuth.mockReturnValue({
      token: null,
      usuario: null,
      carregando: false,
      login,
      logout: vi.fn(),
    })

    renderLogin()

    const campoUsuario = screen.getByLabelText('Código ou usuário')
    const campoSenha = screen.getByLabelText('Senha')

    await user.type(campoUsuario, 'AUD001')
    await user.type(campoSenha, 'senha-errada')
    await user.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Credenciais inválidas.')
    expect(campoUsuario).toHaveValue('AUD001')
    expect(campoSenha).toHaveValue('senha-errada')
  })

  it('redireciona para a raiz quando o usuário já está autenticado', () => {
    mockUseAuth.mockReturnValue({
      token: 'tok',
      usuario: {
        id: 1,
        codigo: 'ADM01',
        nome_completo: 'Maria Silva',
        username: 'maria',
        role: 'ADMIN',
        ativo: true,
        gerente_id: null,
        cargo_funcional: null,
        criado_em: '2026-01-01T00:00:00Z',
      },
      carregando: false,
      login: vi.fn(),
      logout: vi.fn(),
    })

    renderLogin()

    expect(screen.getByText('Dashboard')).toBeInTheDocument()
  })
})
