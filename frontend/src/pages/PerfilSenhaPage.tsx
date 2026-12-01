import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Paper from '@mui/material/Paper'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation } from '@tanstack/react-query'
import { type FormEvent, useState } from 'react'
import { alterarPropriaSenha } from '../api/auth'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/useAuth'
import { AppShell } from '../components/AppShell'

const TEM_LETRA = /[a-zA-Z]/
const TEM_NUMERO = /\d/
const TAMANHO_MINIMO_SENHA = 8

interface ErrosValidacaoSenha {
  senhaAtual?: string
  novaSenha?: string
  confirmarNovaSenha?: string
}

function validarFormularioSenha(
  senhaAtual: string,
  novaSenha: string,
  confirmarNovaSenha: string,
): ErrosValidacaoSenha {
  const erros: ErrosValidacaoSenha = {}

  if (!senhaAtual) {
    erros.senhaAtual = 'Informe sua senha atual.'
  }

  if (novaSenha.length < TAMANHO_MINIMO_SENHA) {
    erros.novaSenha = 'A nova senha deve ter no mínimo 8 caracteres.'
  } else if (!TEM_LETRA.test(novaSenha) || !TEM_NUMERO.test(novaSenha)) {
    erros.novaSenha = 'A nova senha deve conter ao menos uma letra e um número.'
  } else if (senhaAtual && novaSenha === senhaAtual) {
    erros.novaSenha = 'A nova senha deve ser diferente da senha atual.'
  }

  if (confirmarNovaSenha !== novaSenha) {
    erros.confirmarNovaSenha = 'A confirmação não confere com a nova senha.'
  }

  return erros
}

export function PerfilSenhaPage() {
  const { token } = useAuth()
  const [senhaAtual, setSenhaAtual] = useState('')
  const [novaSenha, setNovaSenha] = useState('')
  const [confirmarNovaSenha, setConfirmarNovaSenha] = useState('')
  const [erros, setErros] = useState<ErrosValidacaoSenha>({})
  const [sucesso, setSucesso] = useState(false)

  const mutation = useMutation({
    mutationFn: (payload: { senha_atual: string; nova_senha: string }) =>
      alterarPropriaSenha(token!, payload),
    onSuccess: () => {
      setSenhaAtual('')
      setNovaSenha('')
      setConfirmarNovaSenha('')
      setErros({})
      setSucesso(true)
    },
  })

  const erroApi =
    mutation.error instanceof ApiError
      ? mutation.error.message
      : mutation.error
        ? 'Não foi possível alterar a senha.'
        : null

  const handleSubmit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    if (mutation.isPending) return

    setSucesso(false)
    const errosEncontrados = validarFormularioSenha(senhaAtual, novaSenha, confirmarNovaSenha)
    setErros(errosEncontrados)

    if (Object.keys(errosEncontrados).length > 0) {
      return
    }

    mutation.mutate({
      senha_atual: senhaAtual,
      nova_senha: novaSenha,
    })
  }

  return (
    <AppShell>
      <Typography variant="h5" component="h1" sx={{ mb: 0.75, fontWeight: 700 }}>
        Alterar senha
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3, maxWidth: '65ch' }}>
        Atualize sua senha de acesso ao SGA. Use no mínimo 8 caracteres contendo ao menos uma letra
        e um número.
      </Typography>

      <Paper sx={{ p: 3, maxWidth: 520 }}>
        <Box
          component="form"
          noValidate
          onSubmit={handleSubmit}
          sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}
        >
          {sucesso && (
            <Alert severity="success">
              Senha alterada com sucesso. Use a nova senha no próximo acesso.
            </Alert>
          )}
          {erroApi && <Alert severity="error">{erroApi}</Alert>}

          <TextField
            id="senha-atual"
            label="Senha atual"
            type="password"
            size="small"
            fullWidth
            required
            autoComplete="current-password"
            value={senhaAtual}
            error={Boolean(erros.senhaAtual)}
            helperText={erros.senhaAtual}
            onChange={(e) => {
              setSenhaAtual(e.target.value)
              if (erros.senhaAtual) setErros((prev) => ({ ...prev, senhaAtual: undefined }))
            }}
          />

          <TextField
            id="nova-senha"
            label="Nova senha"
            type="password"
            size="small"
            fullWidth
            required
            autoComplete="new-password"
            value={novaSenha}
            error={Boolean(erros.novaSenha)}
            helperText={
              erros.novaSenha ?? 'Mínimo 8 caracteres, com ao menos uma letra e um número.'
            }
            onChange={(e) => {
              setNovaSenha(e.target.value)
              if (erros.novaSenha) setErros((prev) => ({ ...prev, novaSenha: undefined }))
            }}
          />

          <TextField
            id="confirmar-nova-senha"
            label="Confirmar nova senha"
            type="password"
            size="small"
            fullWidth
            required
            autoComplete="new-password"
            value={confirmarNovaSenha}
            error={Boolean(erros.confirmarNovaSenha)}
            helperText={erros.confirmarNovaSenha}
            onChange={(e) => {
              setConfirmarNovaSenha(e.target.value)
              if (erros.confirmarNovaSenha) {
                setErros((prev) => ({ ...prev, confirmarNovaSenha: undefined }))
              }
            }}
          />

          <Box sx={{ mt: 1 }}>
            <Button
              type="submit"
              variant="contained"
              disabled={mutation.isPending}
              sx={{ height: 40, px: 2.5 }}
            >
              {mutation.isPending ? 'Salvando…' : 'Alterar senha'}
            </Button>
          </Box>
        </Box>
      </Paper>
    </AppShell>
  )
}
