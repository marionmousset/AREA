import { Dialog } from 'radix-ui'
import { useTranslation } from 'react-i18next'
import './dialog.css'

interface Props {
  onConfirm: () => void
}

export default function ConfirmDeleteDialog({ onConfirm }: Props) {
  const { t } = useTranslation()

  return (
    <Dialog.Root>
      <Dialog.Trigger asChild>
        <button type="button">{t('workflows.delete.trigger')}</button>
      </Dialog.Trigger>

      <Dialog.Portal>
        <Dialog.Overlay className="dialog-overlay" />
        <Dialog.Content className="dialog-content">
          <Dialog.Title>{t('workflows.delete.title')}</Dialog.Title>
          <Dialog.Description>{t('workflows.delete.description')}</Dialog.Description>

          <div className="dialog-actions">
            <Dialog.Close asChild>
              <button type="button">{t('workflows.delete.cancel')}</button>
            </Dialog.Close>
            <Dialog.Close asChild>
              <button type="button" onClick={onConfirm}>
                {t('workflows.delete.confirm')}
              </button>
            </Dialog.Close>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}