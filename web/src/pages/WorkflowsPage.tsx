import { useTranslation } from 'react-i18next'
import ConfirmDeleteDialog from '../components/ConfirmDeleteDialog'

export default function WorkflowPage() {
  <ConfirmDeleteDialog onConfirm={() => console.log('deleted')} />
  const { t } = useTranslation()
  return <h1>{t('pages.workflows')}</h1>
}