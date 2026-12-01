import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '../api/client'
import { PerfilSenhaPage } from './PerfilSenhaPage'

const alterarPropriaSenhaMock = vi.fn()

vi.mock('../auth/useAuth', () => ({
  useAuth: () => ({
    token: 'token-auditor',
    usuario: {
      id: 2,
      codigo: 'AUD-010',
      nome_completo: 'Auditora Maria',
      username: 'maria.auditora',
      role: 'AUDITOR',
      cargo_funcional: 'Auditor Pleno',
      ativo: true,
      gerente_id: 1,
      criado_em: '2026-11-27T10:00:00Z',
    },
    logout: vi.fn(),
  }),
}))

vi.mock('../api/auth', () => ({
  alterarPropriaSenha: (
    token: string,
    body: { senha_atual: string; nova_senha: string },
  ) => alterarPropriaSenhaMock(token, body),
}))

function renderizarPagina() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={['/perfil/senha']}>
        <PerfilSenhaPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('PerfilSenhaPage', () => {
  beforeEach(() => {
    alterarPropriaSenhaMock.mockReset()
  })

  it('bloqueia envio no cliente quando a confirmação não confere ou a nova senha é igual à atual', async () => {
    const user = userEvent.setup()
    renderizarPagina()

    // Caso 1: confirmação divergente
    await user.type(screen.getByLabelText(/^Senha atual/i), 'SenhaAtual1')
    await user.type(screen.getByLabelText(/^Nova senha/i), 'NovaSenha2')
    await user.type(screen.getByLabelText(/^Confirmar nova senha/i), 'OutraSenha3')
    await user.click(screen.getByRole('button', { name: 'Alterar senha' }))

    expect(
      screen.getByText('A confirmação não confere com a nova senha.'),
    ).toBeInTheDocument()
    expect(alterarPropriaSenhaMock).not.toHaveBeenCalled()

    // Caso 2: nova senha igual à senha atual
    await user.clear(screen.getByLabelText(/^Nova senha/i))
    await user.clear(screen.getByLabelText(/^Confirmar nova senha/i))
    await user.type(screen.getByLabelText(/^Nova senha/i), 'SenhaAtual1')
    await user.type(screen.getByLabelText(/^Confirmar nova senha/i), 'SenhaAtual1')
    await user.click(screen.getByRole('button', { name: 'Alterar senha' }))

    expect(
      screen.getByText('A nova senha deve ser diferente da senha atual.'),
    ).toBeInTheDocument()
    expect(alterarPropriaSenhaMock).not.toHaveBeenCalled()
  })

  it('envia alteração para alterarPropriaSenha, exibe confirmação e limpa os campos', async () => {
    alterarPropriaSenhaMock.mockImplementation(async () => undefined)
    const user = userEvent.setup()
    renderizarPagina()

    await user.type(screen.getByLabelText(/^Senha atual/i), 'SenhaAtual1')
    await user.type(screen.getByLabelText(/^Nova senha/i), 'NovaSenha2026')
    await user.type(screen.getByLabelText(/^Confirmar nova senha/i), 'NovaSenha2026')
    await user.click(screen.getByRole('button', { name: 'Alterar senha' }))

    await waitFor(() => {
      expect(alterarPropriaSenhaMock).toHaveBeenCalledWith('token-auditor', {
        senha_atual: 'SenhaAtual1',
        nova_senha: 'NovaSenha2026',
      })
    })

    expect(
      await screen.findByText(/Senha alterada com sucesso/i),
    ).toBeInTheDocument()
    expect(screen.getByLabelText(/^Senha atual/i)).toHaveValue('')
    expect(screen.getByLabelText(/^Nova senha/i)).toHaveValue('')
    expect(screen.getByLabelText(/^Confirmar nova senha/i)).toHaveValue('')
  })

  it('exibe erro retornado pela API quando a senha atual é rejeitada', async () => {
    alterarPropriaSenhaMock.mockImplementation(async () => {
      throw new ApiError(400, { detail: 'Senha atual incorreta.' })
    })
    const user = userEvent.setup()
    renderizarPagina()

    await user.type(screen.getByLabelText(/^Senha atual/i), 'Errada123')
    await user.type(screen.getByLabelText(/^Nova senha/i), 'NovaSenha2026')
    await user.type(screen.getByLabelText(/^Confirmar nova senha/i), 'NovaSenha2026')
    await user.click(screen.getByRole('button', { name: 'Alterar senha' }))

    expect(await screen.findByText('Senha atual incorreta.')).toBeInTheDocument()
  })
})
