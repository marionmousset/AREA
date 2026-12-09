import { useTranslation } from 'react-i18next'
import QueryState from '../components/QueryState'
import { useServices } from '../hooks/useServices'

export default function ServicesPage() {
  const { data, isPending, error } = useServices()
  const { t } = useTranslation()

  return (
    <>
      <h1>{t('pages.services')}</h1>
      <QueryState isPending={isPending} error={error} data={data}>
        {(services) => (
          <ul>
            {services.map((s) => (
              <li key={s.id}>{s.name}</li>
            ))}
          </ul>
        )}
      </QueryState>
    </>
  )
}