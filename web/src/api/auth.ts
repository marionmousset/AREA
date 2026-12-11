import { apiClient } from './client'

export async function registerUser(input: { username: string; email: string; password: string }) {
  const { data, error } = await apiClient.POST('/api/v1/auth/register', {
    body: input,
  })
  if (error) throw error
  return data
}

export async function loginUser(input: { identifier: string; password: string }) {
  const { data, error } = await apiClient.POST('/api/v1/auth/login', {
    body: { ...input, client: 'web' },
  })
  if (error) throw error
  return data
}