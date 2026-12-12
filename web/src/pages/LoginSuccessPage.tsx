import { useEffect } from 'react'
import { useNavigate } from 'react-router'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../hooks/useAuth'

export default function LoginSuccessPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { setAuthenticated } = useAuth()

  useEffect(() => {
    setAuthenticated(true)
  }, [setAuthenticated])

  return (
    <>
      <h1>{t('auth.loginSuccess.title')}</h1>
      <p>{t('auth.loginSuccess.message')}</p>
      <button type="button" onClick={() => navigate('/workflows')}>
        {t('auth.loginSuccess.goToWorkflows')}
      </button>
    </>
  )
}