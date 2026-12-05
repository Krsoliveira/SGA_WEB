import AssignmentTurnedInOutlinedIcon from '@mui/icons-material/AssignmentTurnedInOutlined'
import PictureAsPdfOutlinedIcon from '@mui/icons-material/PictureAsPdfOutlined'
import VerifiedUserOutlinedIcon from '@mui/icons-material/VerifiedUserOutlined'
import VisibilityOffOutlinedIcon from '@mui/icons-material/VisibilityOffOutlined'
import VisibilityOutlinedIcon from '@mui/icons-material/VisibilityOutlined'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import IconButton from '@mui/material/IconButton'
import InputAdornment from '@mui/material/InputAdornment'
import Paper from '@mui/material/Paper'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useState, type FormEvent } from 'react'
import { Navigate } from 'react-router-dom'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/useAuth'

const PILARES = [
  {
    icone: VerifiedUserOutlinedIcon,
    titulo: 'Conformidade padronizada',
    descricao: 'Auditorias conduzidas a partir de POPs versionados e checklists controlados.',
  },
  {
    icone: AssignmentTurnedInOutlinedIcon,
    titulo: 'Revisão e segregação de funções',
    descricao: 'Fluxo hierárquico de submissão, aprovação e trilha auditável de decisões.',
  },
  {
    icone: PictureAsPdfOutlinedIcon,
    titulo: 'Evidências e emissão em PDF',
    descricao: 'Registro seguro de anexos e geração de relatórios oficiais imutáveis.',
  },
] as const

function SgaLoginEmblem() {
  return (
    <Box
      sx={{
        width: 44,
        height: 44,
        borderRadius: '12px',
        display: 'grid',
        placeItems: 'center',
        flexShrink: 0,
        bgcolor: 'rgba(56, 189, 248, 0.10)',
        border: '1px solid rgba(56, 189, 248, 0.28)',
        boxShadow: '0 0 20px rgba(56, 189, 248, 0.30)',
      }}
    >
      <Box
        component="svg"
        viewBox="0 0 40 40"
        width={34}
        height={34}
        aria-hidden
        sx={{ display: 'block' }}
      >
        <defs>
          <linearGradient id="sga-login-shield" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#38BDF8" />
            <stop offset="100%" stopColor="#1E40AF" />
          </linearGradient>
        </defs>
        <path
          d="M20 3.5L6.5 9.2v10c0 8.5 5.8 16.3 13.5 18.3 7.7-2 13.5-9.8 13.5-18.3v-10L20 3.5z"
          fill="url(#sga-login-shield)"
        />
        <path
          d="M14.5 20.2l3.8 3.8 7.8-8"
          fill="none"
          stroke="#FFFFFF"
          strokeWidth="2.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </Box>
    </Box>
  )
}

export function LoginPage() {
  const { usuario, login, carregando } = useAuth()
  const [identificador, setIdentificador] = useState('')
  const [senha, setSenha] = useState('')
  const [mostrarSenha, setMostrarSenha] = useState(false)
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
    <Box
      sx={{
        minHeight: '100vh',
        bgcolor: '#0B0E14',
        backgroundImage: [
          'radial-gradient(ellipse 65% 55% at 12% 10%, rgba(56, 189, 248, 0.14), transparent 60%)',
          'radial-gradient(ellipse 50% 45% at 88% 90%, rgba(30, 64, 175, 0.18), transparent 60%)',
        ].join(', '),
        display: 'grid',
        gridTemplateColumns: { xs: '1fr', md: 'minmax(400px, 48%) 1fr' },
        gridTemplateRows: { xs: 'auto 1fr', md: '1fr' },
        gap: { xs: 2, md: 3 },
        p: { xs: 2, sm: 3 },
      }}
    >
      <Box
        sx={{
          bgcolor: '#121722',
          backgroundImage:
            'radial-gradient(ellipse 80% 60% at 15% 0%, rgba(56, 189, 248, 0.12), transparent 55%)',
          borderRadius: '24px',
          border: '1px solid rgba(255, 255, 255, 0.08)',
          boxShadow: '0 16px 40px rgba(0, 0, 0, 0.36)',
          color: '#F1F5F9',
          px: { xs: 3, sm: 4, md: 5 },
          py: { xs: 3, md: 5 },
          display: 'flex',
          flexDirection: 'column',
          justifyContent: { xs: 'center', md: 'space-between' },
          gap: { xs: 1.5, md: 4 },
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <SgaLoginEmblem />
          <Box>
            <Typography
              variant="h6"
              sx={{ color: '#F1F5F9', fontWeight: 700, lineHeight: 1.2, letterSpacing: '0.01em' }}
            >
              SGA
            </Typography>
            <Typography variant="caption" sx={{ color: '#94A3B8' }}>
              Sistema de Gestão de Auditorias
            </Typography>
          </Box>
        </Box>

        <Box sx={{ display: { xs: 'none', md: 'block' }, maxWidth: 480 }}>
          <Typography
            variant="h4"
            sx={{ color: '#F1F5F9', fontWeight: 700, mb: 2, lineHeight: 1.2 }}
          >
            Governança, conformidade e rastreabilidade operacional
          </Typography>
          <Typography variant="body1" sx={{ color: '#94A3B8', mb: 3.5 }}>
            Centralize auditorias baseadas em POPs, acompanhe pendências e garanta decisões
            auditáveis em toda a rede de unidades.
          </Typography>

          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
            {PILARES.map((pilar) => {
              const Icone = pilar.icone
              return (
                <Box
                  key={pilar.titulo}
                  sx={{
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: 2,
                    p: 1.75,
                    borderRadius: '16px',
                    bgcolor: '#0F131C',
                    border: '1px solid rgba(255, 255, 255, 0.06)',
                  }}
                >
                  <Box
                    aria-hidden
                    sx={{
                      width: 40,
                      height: 40,
                      borderRadius: '12px',
                      bgcolor: 'rgba(56, 189, 248, 0.12)',
                      border: '1px solid rgba(56, 189, 248, 0.22)',
                      color: '#38BDF8',
                      display: 'grid',
                      placeItems: 'center',
                      flexShrink: 0,
                    }}
                  >
                    <Icone fontSize="small" />
                  </Box>
                  <Box>
                    <Typography variant="subtitle2" sx={{ color: '#F1F5F9', fontWeight: 600 }}>
                      {pilar.titulo}
                    </Typography>
                    <Typography variant="body2" sx={{ color: '#94A3B8', mt: 0.25 }}>
                      {pilar.descricao}
                    </Typography>
                  </Box>
                </Box>
              )
            })}
          </Box>
        </Box>

        <Typography
          variant="caption"
          sx={{ color: '#64748B', display: { xs: 'none', md: 'block' } }}
        >
          Acesso restrito a colaboradores autorizados.
        </Typography>
      </Box>

      <Box
        sx={{
          display: 'grid',
          placeItems: 'center',
          px: { xs: 0, sm: 2 },
          py: { xs: 2, md: 4 },
        }}
      >
        <Paper
          sx={{
            p: { xs: 3, sm: 4.5 },
            width: '100%',
            maxWidth: 440,
            bgcolor: '#141923',
            borderRadius: '24px',
            border: '1px solid rgba(255, 255, 255, 0.08)',
            boxShadow: '0 20px 50px rgba(0, 0, 0, 0.42)',
          }}
        >
          <Typography
            variant="h5"
            component="h1"
            sx={{ color: 'text.primary', fontWeight: 700, mb: 0.75 }}
          >
            Entrar no SGA
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
            Informe suas credenciais corporativas para continuar.
          </Typography>

          {erro && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {erro}
            </Alert>
          )}

          <Box component="form" onSubmit={onSubmit} noValidate>
            <TextField
              fullWidth
              margin="normal"
              label="Código ou usuário"
              autoComplete="username"
              value={identificador}
              onChange={(e) => setIdentificador(e.target.value)}
              disabled={enviando}
            />
            <TextField
              fullWidth
              margin="normal"
              type={mostrarSenha ? 'text' : 'password'}
              label="Senha"
              autoComplete="current-password"
              value={senha}
              onChange={(e) => setSenha(e.target.value)}
              disabled={enviando}
              slotProps={{
                input: {
                  endAdornment: (
                    <InputAdornment position="end">
                      <IconButton
                        type="button"
                        onClick={() => setMostrarSenha((prev) => !prev)}
                        aria-label={mostrarSenha ? 'Ocultar senha' : 'Mostrar senha'}
                        edge="end"
                        disabled={enviando}
                        sx={{ color: 'text.secondary' }}
                      >
                        {mostrarSenha ? (
                          <VisibilityOffOutlinedIcon fontSize="small" />
                        ) : (
                          <VisibilityOutlinedIcon fontSize="small" />
                        )}
                      </IconButton>
                    </InputAdornment>
                  ),
                },
              }}
            />
            <Button
              type="submit"
              fullWidth
              variant="contained"
              size="large"
              sx={{ mt: 2.5, py: 1.35 }}
              disabled={enviando}
            >
              {enviando ? 'Entrando…' : 'Entrar'}
            </Button>
          </Box>
        </Paper>
      </Box>
    </Box>
  )
}
