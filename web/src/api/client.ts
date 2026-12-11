import { createApiClient } from '@area/api-client'
const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8080'


export const apiClient = createApiClient(API_URL)

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!response.ok) {
    throw new ApiError(response.status, `Request failed (${response.status})`)
  }
  return response.json() as Promise<T>
}