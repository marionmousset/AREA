import { useState, type FormEvent } from 'react'
import { useLocation, Link } from 'react-router'
import { useTranslation } from 'react-i18next'
import { useResendConfirmation } from '../hooks/useResendConfirmation'
import { asApiError } from '../hooks/useRegister'
import FormError from '../components/FormError'

const RESEND_COOLDOWN_SECONDS = 60

export default function CheckInboxPage() {
  const { t } = useTranslation()
  const location = useLocation()
  const stateEmail = (location.state as { email?: string } | null)?.email

  const [email, setEmail] = useState(stateEmail ?? '')
  const [cooldown, setCooldown] = useState(0)
  const [feedback, setFeedback] = useState<string | null>(null)
  const [feedbackError, setFeedbackError] = useState<string | null>(null)
  const resendMutation = useResendConfirmation()

  function startCooldown() {
    setCooldown(RESEND_COOLDOWN_SECONDS)
    const interval = setInterval(() => {
      setCooldown((current) => {
        if (current <= 1) {
          clearInterval(interval)
          return 0
        }
        return current - 1
      })
    }, 1000)
  }

  async function handleResend(event: FormEvent) {
    event.preventDefault()
    setFeedback(null)
    setFeedbackError(null)

    if (!email) {
      setFeedbackError(t('auth.checkInbox.errors.emailRequired'))
      return
    }

    try {
      await resendMutation.mutateAsync(email.trim().toLowerCase())
      setFeedback(t('auth.checkInbox.resendSuccess'))
      startCooldown()
    } catch (error) {
      const apiError = asApiError(error)
      setFeedbackError(apiError?.message ?? t('common.unexpectedError'))
    }
  }

  return (
    <>
      <h1>{t('auth.checkInbox.title')}</h1>
      <p>
        {stateEmail
          ? t('auth.checkInbox.messageWithEmail', { email: stateEmail })
          : t('auth.checkInbox.message')}
      </p>

      <form onSubmit={handleResend} noValidate>
        {!stateEmail && (
          <>
            <label htmlFor="resend-email">{t('auth.register.email')}</label>
            <input
              id="resend-email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              aria-describedby={feedbackError ? 'resend-error' : undefined}
              aria-invalid={Boolean(feedbackError)}
            />
          </>
        )}

        {feedback && <p role="status">{feedback}</p>}
        {feedbackError && <FormError id="resend-error">{feedbackError}</FormError>}

        <button type="submit" disabled={resendMutation.isPending || cooldown > 0}>
          {resendMutation.isPending
            ? t('common.loading')
            : cooldown > 0
              ? t('auth.checkInbox.resendCooldown', { seconds: cooldown })
              : t('auth.checkInbox.resendButton')}
        </button>
      </form>

      <p>
        <Link to="/login">{t('auth.login.title')}</Link>
      </p>
    </>
  )
}