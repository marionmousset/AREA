import type { ReactNode } from 'react'

interface Props<T> {
  isPending: boolean
  error: Error | null
  data: T | undefined
  children: (data: T) => ReactNode
}

export default function QueryState<T>({ isPending, error, data, children }: Props<T>) {
  if (isPending) return <p role="status">Loading…</p>
  if (error) return <p role="alert">Something went wrong: {error.message}</p>
  if (data === undefined) return null
  return <>{children(data)}</>
}