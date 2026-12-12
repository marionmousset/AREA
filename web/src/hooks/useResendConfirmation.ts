import { useMutation } from '@tanstack/react-query'
import { resendConfirmation } from '../api/auth'

export function useResendConfirmation() {
  return useMutation({
    mutationFn: (email: string) => resendConfirmation(email),
  })
}