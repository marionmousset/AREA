import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import i18n from '../i18n'
import LoginPage from './LoginPage'

const mocks = vi.hoisted(() => ({ POST: vi.fn() }))
vi.mock('../api/client', () => ({ apiClient: { POST: mocks.POST } }))

function renderPage() {
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('LoginPage', () => {
  beforeAll(async () => {
    await i18n.changeLanguage('en')
  })

  afterEach(() => cleanup())

  beforeEach(() => mocks.POST.mockReset())

  it('requires both fields', async () => {
    const user = userEvent.setup()
    renderPage()

    await user.click(screen.getByRole('button', { name: 'Log in' }))

    expect(await screen.findAllByRole('alert')).toHaveLength(2)
  })

  it('shows a resend link when the email is not confirmed', async () => {
  const user = userEvent.setup()
  mocks.POST.mockResolvedValue({
    data: undefined,
    error: { code: 'email_not_confirmed', message: 'Please confirm your email before logging in.' },
  })
  renderPage()

  await user.type(screen.getByLabelText('Username or email'), 'ari@example.com')
  await user.type(screen.getByLabelText('Password'), 'password123')
  await user.click(screen.getByRole('button', { name: 'Log in' }))

  expect(await screen.findByRole('link', { name: 'Resend the confirmation email' })).toBeInTheDocument()
})

  it('shows invalid credentials message', async () => {
  const user = userEvent.setup()
  mocks.POST.mockResolvedValue({
    data: undefined,
    error: { code: 'invalid_credentials', message: 'Invalid username/email or password.' },
  })
  renderPage()

  await user.type(screen.getByLabelText('Username or email'), 'ari')
  await user.type(screen.getByLabelText('Password'), 'wrong')
  await user.click(screen.getByRole('button', { name: 'Log in' }))

  expect(await screen.findByText('Invalid username/email or password.')).toBeInTheDocument()
})
})