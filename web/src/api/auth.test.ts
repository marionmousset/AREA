import { describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({ POST: vi.fn() }))
vi.mock('./client', () => ({ apiClient: { POST: mocks.POST } }))

import { loginUser, registerUser, resendConfirmation } from './auth'

describe('auth api', () => {
  it('registerUser returns data on success', async () => {
    mocks.POST.mockResolvedValue({ data: { message: 'ok' }, error: undefined })

    const result = await registerUser({ username: 'ari', email: 'a@b.com', password: 'password123' })

    expect(mocks.POST).toHaveBeenCalledWith('/api/v1/auth/register', {
      body: { username: 'ari', email: 'a@b.com', password: 'password123' },
    })
    expect(result).toEqual({ message: 'ok' })
  })

  it('registerUser throws the API error on failure', async () => {
    mocks.POST.mockResolvedValue({ data: undefined, error: { code: 'account_already_exists' } })

    await expect(
      registerUser({ username: 'ari', email: 'a@b.com', password: 'password123' }),
    ).rejects.toEqual({ code: 'account_already_exists' })
  })

  it('loginUser sends client: web', async () => {
    mocks.POST.mockResolvedValue({ data: { access_token: 't' }, error: undefined })

    await loginUser({ identifier: 'ari', password: 'secret' })

    expect(mocks.POST).toHaveBeenCalledWith('/api/v1/auth/login', {
      body: { identifier: 'ari', password: 'secret', client: 'web' },
    })
  })

  it('resendConfirmation calls the right endpoint', async () => {
    mocks.POST.mockResolvedValue({ data: { message: 'ok' }, error: undefined })

    await resendConfirmation('a@b.com')

    expect(mocks.POST).toHaveBeenCalledWith('/api/v1/auth/resend-confirmation', {
      body: { email: 'a@b.com' },
    })
  })
})