import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import { useMutation } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { loginUser } from '../api/auth'
import { asApiError } from '../hooks/useRegister'
import FormError from '../components/FormError'

export default function LoginPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const loginMutation = useMutation({ mutationFn: loginUser })

  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<{ identifier?: string; password?: string }>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [needsConfirmation, setNeedsConfirmation] = useState(false)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setFormError(null)
    setNeedsConfirmation(false)

    const nextErrors: typeof errors = {}
    if (!identifier) nextErrors.identifier = t('auth.login.errors.identifierRequired')
    if (!password) nextErrors.password = t('auth.login.errors.passwordRequired')
    setErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) return

    try {
      await loginMutation.mutateAsync({ identifier, password })
      navigate('/login-success')
    } catch (error) {
      const apiError = asApiError(error)
      if (apiError?.code === 'email_not_confirmed') {
        setFormError(t('auth.login.errors.emailNotConfirmed'))
        setNeedsConfirmation(true)
      } else if (apiError?.code === 'invalid_credentials') {
        setFormError(t('auth.login.errors.invalidCredentials'))
      } else if (apiError) {
        setFormError(apiError.message)
      } else {
        setFormError(t('common.unexpectedError'))
      }
    }
  }

  return (
    <>
      <h1>{t('auth.login.title')}</h1>
      <form onSubmit={handleSubmit} noValidate>
        {formError && <FormError>{formError}</FormError>}
        {needsConfirmation && identifier.includes('@') && (
         <p>
           <Link to="/check-inbox" state={{ email: identifier.trim().toLowerCase() }}>
             {t('auth.login.resendLink')}
           </Link>
         </p>
        )}

        <label htmlFor="identifier">{t('auth.login.identifier')}</label>
        <input
          id="identifier"
          value={identifier}
          onChange={(e) => setIdentifier(e.target.value)}
          autoComplete="username"
          aria-invalid={Boolean(errors.identifier)}
          aria-describedby={errors.identifier ? 'identifier-error' : undefined}
        />
        {errors.identifier && <FormError id="identifier-error">{errors.identifier}</FormError>}

        <label htmlFor="login-password">{t('auth.login.password')}</label>
        <input
          id="login-password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
          aria-invalid={Boolean(errors.password)}
          aria-describedby={errors.password ? 'login-password-error' : undefined}
        />
        {errors.password && <FormError id="login-password-error">{errors.password}</FormError>}

        <button type="submit" disabled={loginMutation.isPending}>
          {loginMutation.isPending ? t('common.loading') : t('auth.login.submit')}
        </button>
      </form>

      <p>
        {t('Account')} <Link to="/register">{t('auth.register.title')}</Link>
      </p>
    </>
  )
}