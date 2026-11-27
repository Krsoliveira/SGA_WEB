import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { UsuariosPage } from './UsuariosPage'

vi.mock('../../auth/useAuth', () => ({
  useAuth: () => ({
    token: 'token-admin',
    usuario: { id: 1, nome_completo: 'Administrador Master', role: 'ADMIN' },
    logout: vi.fn(),
  }),
}))

const desativarUsuarioMock = vi.fn(async (_token: string, id: number) => ({
  id,
  codigo: 'AUD-010',
  nome_completo: 'Auditora Maria',
  username: 'maria.auditora',
  role: 'AUDITOR',
  ativo: false,
  gerente_id: null,
  criado_em: '2026-11-27T10:00:00Z',
}))

vi.mock('../../api/usuarios', () => ({
  listarUsuarios: vi.fn(async () => ({
    items: [
      {
        id: 1,
        codigo: 'ADM-001',
        nome_completo: 'Administrador Master',
        username: 'admin.master',
        role: 'ADMIN',
        ativo: true,
        gerente_id: null,
        criado_em: '2026-11-01T10:00:00Z',
      },
      {
        id: 2,
        codigo: 'AUD-010',
        nome_completo: 'Auditora Maria',
        username: 'maria.auditora',
        role: 'AUDITOR',
        ativo: true,
        gerente_id: 1,
        criado_em: '2026-11-27T10:00:00Z',
      },
    ],
    total: 2,
    page: 1,
    size: 100,
    total_pages: 1,
  })),
  criarUsuario: vi.fn(),
  atualizarUsuario: vi.fn(),
  desativarUsuario: (token: string, id: number) => desativarUsuarioMock(token, id),
}))

describe('UsuariosPage', () => {
  it('CA-04: lista colaboradores, bloqueia auto-desativação e desativa outro colaborador com confirmação', async () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    })
    const user = userEvent.setup()

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <UsuariosPage />
        </MemoryRouter>
      </QueryClientProvider>,
    )

    await waitFor(() => {
      expect(screen.getByText('Auditora Maria')).toBeInTheDocument()
    })

    // Botão de desativar a própria conta fica desabilitado
    expect(
      screen.getByRole('button', { name: 'Desativar Administrador Master' }),
    ).toBeDisabled()

    // Desativar Auditora Maria abre diálogo e chama DELETE /usuarios/2
    await user.click(screen.getByRole('button', { name: 'Desativar Auditora Maria' }))
    await user.click(screen.getByRole('button', { name: 'Confirmar desativação' }))

    await waitFor(() => {
      expect(desativarUsuarioMock).toHaveBeenCalledWith('token-admin', 2)
    })
  })
})
