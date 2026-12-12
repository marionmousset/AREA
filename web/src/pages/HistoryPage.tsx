import { useTranslation } from 'react-i18next'

export default function HistoryPage() {
  const { t } = useTranslation()
  return <h1>{t('pages.history')}</h1>
}
