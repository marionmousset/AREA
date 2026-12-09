import { Link } from 'react-router'
import { useTranslation } from 'react-i18next'
import AppRoutes from './routes/AppRoutes'
import LanguageSwitcher from './components/LanguageSwitcher'

export default function App() {
  const { t } = useTranslation()
  return (
    <>
      <header>
        <nav>
          <Link to="/login">{t('nav.login')}</Link>{' | '}
          <Link to="/services">{t('nav.services')}</Link>{' | '}
          <Link to="/workflows">{t('nav.workflows')}</Link>{' | '}
          <Link to="/history">{t('nav.history')}</Link>
        </nav>
        <LanguageSwitcher />
      </header>
      <main>
        <AppRoutes />
      </main>
    </>
  )
}