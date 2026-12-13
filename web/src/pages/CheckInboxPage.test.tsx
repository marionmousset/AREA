import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import i18n from '../i18n'
import CheckInboxPage from './CheckInboxPage'

const mocks = vi.hoisted(() => ({ mutateAsync: vi.fn() }))
vi.mock('../hooks/useResendConfirmation', () => ({
  useResendConfirmation: () => ({ mutateAsync: mocks.mutateAsync, isPending: false }),
}))

describe('CheckInboxPage', () => {
  beforeAll(async () => {
    await i18n.changeLanguage('en')
  })

  afterEach(() => cleanup())

  beforeEach(() => mocks.mutateAsync.mockReset())

  it('shows an email field when no email is known', () => {
    render(
      <MemoryRouter initialEntries={['/check-inbox']}>
        <CheckInboxPage />
      </MemoryRouter>,
    )
    expect(screen.getByLabelText('Email')).toBeInTheDocument()
  })

  it('pre-fills the message when an email is known', () => {
    render(
      <MemoryRouter initialEntries={[{ pathname: '/check-inbox', state: { email: 'ari@example.com' } }]}>
        <CheckInboxPage />
      </MemoryRouter>,
    )
    expect(screen.queryByLabelText('Email')).not.toBeInTheDocument()
    expect(screen.getByText(/ari@example.com/)).toBeInTheDocument()
  })

  it('shows success feedback and disables the button after resend', async () => {
    const user = userEvent.setup()
    mocks.mutateAsync.mockResolvedValue({ message: 'ok' })
    render(
      <MemoryRouter initialEntries={[{ pathname: '/check-inbox', state: { email: 'ari@example.com' } }]}>
        <CheckInboxPage />
      </MemoryRouter>,
    )

    await user.click(screen.getByRole('button', { name: 'Resend email' }))

    expect(await screen.findByRole('status')).toBeInTheDocument()
    expect(screen.getByRole('button')).toBeDisabled()
  })

  it('requires an email before resending when unknown', async () => {
    const user = userEvent.setup()
    render(
      <MemoryRouter initialEntries={['/check-inbox']}>
        <CheckInboxPage />
      </MemoryRouter>,
    )

    await user.click(screen.getByRole('button', { name: 'Resend email' }))

    expect(await screen.findByRole('alert')).toBeInTheDocument()
    expect(mocks.mutateAsync).not.toHaveBeenCalled()
  })
})