import { useMutation } from '@tanstack/react-query'
import { registerUser, type ErrorResponse, type UserRegistration } from '../api/auth'
//import { ApiError } from '../api/client'

export function useRegister() {
  return useMutation({
    mutationFn: (input: UserRegistration) => registerUser(input),
  })
}

export function asApiError(error: unknown): ErrorResponse | null {
  if (error && typeof error === 'object' && 'code' in error && 'message' in error) {
    return error as ErrorResponse
  }
  return null
}