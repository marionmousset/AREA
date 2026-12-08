import QueryState from '../components/QueryState'
import { useServices } from '../hooks/useServices'

export default function ServicesPage() {
  const { data, isPending, error } = useServices()

  return (
    <>
      <h1>Services</h1>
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