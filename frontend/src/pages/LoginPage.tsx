import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Paper from '@mui/material/Paper'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useState, type FormEvent } from 'react'
import { Navigate } from 'react-router-dom'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/useAuth'

export function LoginPage() {
  const { usuario, login, carregando } = useAuth()
  const [identificador, setIdentificador] = useState('')
  const [senha, setSenha] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)

  if (!carregando && usuario) return <Navigate to="/" replace />

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setEnviando(true)
    try {
      await login(identificador.trim(), senha)
    } catch (err) {
      setErro(err instanceof ApiError ? err.message : 'Não foi possível entrar.')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <Box sx={{ minHeight: '100vh', display: 'grid', placeItems: 'center', p: 2 }}>
      <Paper sx={{ p: 4, width: '100%', maxWidth: 420 }} elevation={0}>
        <Typography variant="h5" component="h1" gutterBottom>Entrar no SGA</Typography>
        {erro && <Alert severity="error" sx={{ mb: 2 }}>{erro}</Alert>}
        <Box component="form" onSubmit={onSubmit}>
          <TextField fullWidth margin="normal" label="Código ou usuário" value={identificador} onChange={(e) => setIdentificador(e.target.value)} disabled={enviando} />
          <TextField fullWidth margin="normal" type="password" label="Senha" value={senha} onChange={(e) => setSenha(e.target.value)} disabled={enviando} />
          <Button type="submit" fullWidth variant="contained" sx={{ mt: 2 }} disabled={enviando}>{enviando ? 'Entrando…' : 'Entrar'}</Button>
        </Box>
      </Paper>
    </Box>
  )
}