import { useState, type FormEvent } from 'react'
import { useNavigate, Link } from 'react-router'
import { useTranslation } from 'react-i18next'
import { useRegister, asApiError } from '../hooks/useRegister'
import FormError from '../components/FormError'

interface FieldErrors {
  username?: string
  email?: string
  password?: string
  confirmPassword?: string
}

const USERNAME_PATTERN = /^[a-zA-Z0-9][a-zA-Z0-9_.-]*$/

export default function RegisterPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const registerMutation = useRegister()

  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [formError, setFormError] = useState<string | null>(null)

  function validate(): FieldErrors {
    const errors: FieldErrors = {}

    if (!username) errors.username = t('auth.register.errors.usernameRequired')
    else if (username.length < 3 || username.length > 32 || !USERNAME_PATTERN.test(username)) {
      errors.username = t('auth.register.errors.usernameInvalid')
    }

    if (!email) errors.email = t('auth.register.errors.emailRequired')
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      errors.email = t('auth.register.errors.emailInvalid')
    }

    if (!password) errors.password = t('auth.register.errors.passwordRequired')
    else if (password.length < 8) errors.password = t('auth.register.errors.passwordTooShort')

    if (confirmPassword !== password) {
      errors.confirmPassword = t('auth.register.errors.passwordMismatch')
    }

    return errors
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setFormError(null)

    const errors = validate()
    setFieldErrors(errors)
    if (Object.keys(errors).length > 0) return

    try {
      await registerMutation.mutateAsync({ username, email, password })
      navigate('/check-inbox', { state: { email } })
    } catch (error) {
      const apiError = asApiError(error)
      if (apiError?.code === 'account_already_exists') {
        setFormError(t('auth.register.errors.accountExists'))
      } else if (apiError?.details?.length) {
        const nextErrors: FieldErrors = {}
        for (const detail of apiError.details) {
          const field = detail.field.split('.').pop()
          if (field === 'username' || field === 'email' || field === 'password') {
            nextErrors[field] = detail.message
          }
        }
        setFieldErrors(nextErrors)
      } else if (apiError) {
        setFormError(apiError.message)
      } else {
        setFormError(t('common.unexpectedError'))
      }
    }
  }

  return (
    <>
      <h1>{t('auth.register.title')}</h1>
      <form onSubmit={handleSubmit} noValidate>
        {formError && (
          <p role="alert">{formError}</p>
        )}

        <label htmlFor="username">{t('auth.register.username')}</label>
        <input
          id="username"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          aria-invalid={Boolean(fieldErrors.username)}
          aria-describedby={fieldErrors.username ? 'username-error' : undefined}
        />
        {fieldErrors.username && <FormError id="username-error">{fieldErrors.username}</FormError>}

        <label htmlFor="email">{t('auth.register.email')}</label>
        <input
          id="email"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          aria-invalid={Boolean(fieldErrors.email)}
          aria-describedby={fieldErrors.email ? 'email-error' : undefined}
        />
        {fieldErrors.email && <FormError id="email-error">{fieldErrors.email}</FormError>}

        <label htmlFor="password">{t('auth.register.password')}</label>
        <input
          id="password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          aria-invalid={Boolean(fieldErrors.password)}
          aria-describedby={fieldErrors.password ? 'password-error' : undefined}
        />
        {fieldErrors.password && <FormError id="password-error">{fieldErrors.password}</FormError>}

        <label htmlFor="confirmPassword">{t('auth.register.confirmPassword')}</label>
        <input
          id="confirmPassword"
          type="password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          aria-invalid={Boolean(fieldErrors.confirmPassword)}
          aria-describedby={fieldErrors.confirmPassword ? 'confirm-password-error' : undefined}
        />
        {fieldErrors.confirmPassword && (
          <FormError id="confirm-password-error">{fieldErrors.confirmPassword}</FormError>
        )}

        <button type="submit" disabled={registerMutation.isPending}>
          {registerMutation.isPending ? t('common.loading') : t('auth.register.submit')}
        </button>
      </form>
      <div>
        <button type="button" disabled aria-describedby="oidc-google-hint">
          {t('auth.oidc.google')}
        <p id="oidc-google-hint">{t('auth.oidc.comingSoon')}</p>
        </button>
      </div>

      <p>
        {t('auth.register.hasAccount')} <Link to="/login">{t('auth.login.title')}</Link>
      </p>
    </>
  )
}
 //retirer disabled et ajouter un onClick quand le back aura add la route oidc