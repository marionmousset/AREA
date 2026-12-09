import { useParams } from 'react-router'
import { useTranslation } from 'react-i18next'

export default function WorkflowBuilderPage() {
  const { id } = useParams()
  const { t } = useTranslation()
  return <h1>{t('pages.builder', { id })}</h1>
}