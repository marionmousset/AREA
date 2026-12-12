import { apiClient } from './client'
import type { components } from '@area/api-client'

export type UserRegistration = components['schemas']['UserRegistration']
export type ErrorResponse = components['schemas']['ErrorResponse']

export async function registerUser(input: UserRegistration) {
  const { data, error } = await apiClient.POST('/api/v1/auth/register', {
    body: input,
  })
  if (error) throw error
  return data
}

export async function resendConfirmation(email: string) {
  const { data, error } = await apiClient.POST('/api/v1/auth/resend-confirmation', {
    body: { email },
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