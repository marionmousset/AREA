import { apiFetch } from './client'

export interface ServiceSummary {
  id: string
  name: string
  description: string
}

export function getServices() {
  return apiFetch<ServiceSummary[]>('/api/v1/services') // TODO: confirm with backend la forme de la reponse
}