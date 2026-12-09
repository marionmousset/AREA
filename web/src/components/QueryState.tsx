import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

interface Props<T> {
  isPending: boolean
  error: Error | null
  data: T | undefined
  children: (data: T) => ReactNode
}

export default function QueryState<T>({ isPending, error, data, children }: Props<T>) {
  const { t } = useTranslation()
  if (isPending) return <p role="status">{t('common.loading')}</p>
  if (error) return <p role="alert">{t('errors.generic', { message: error.message })}</p>
  if (data === undefined) return null
  return <>{children(data)}</>
}