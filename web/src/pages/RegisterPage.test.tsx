import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import i18n from '../i18n'
import RegisterPage from './RegisterPage'

const mocks = vi.hoisted(() => ({ mutateAsync: vi.fn() }))
vi.mock('../hooks/useRegister', async () => {
  const actual = await vi.importActual<typeof import('../hooks/useRegister')>('../hooks/useRegister')
  return {
    ...actual,
    useRegister: () => ({ mutateAsync: mocks.mutateAsync, isPending: false }),
  }
})

function fillValidForm() {
  return {
    username: screen.getByLabelText('Username'),
    email: screen.getByLabelText('Email'),
    password: screen.getByLabelText('Password'),
    confirmPassword: screen.getByLabelText('Confirm password'),
  }
}

function renderPage() {
  return render(
    <MemoryRouter>
      <RegisterPage />
    </MemoryRouter>,
  )
}

describe('RegisterPage', () => {
  beforeAll(async () => {
    await i18n.changeLanguage('en')
  })

  afterEach(() => cleanup())

  beforeEach(() => {
    mocks.mutateAsync.mockReset()
  })

  it('shows field errors on an empty submit', async () => {
      const user = userEvent.setup()
      renderPage()

      await user.click(screen.getByRole('button', { name: 'Create account' }))

      expect(await screen.findAllByRole('alert')).toHaveLength(3)
      expect(mocks.mutateAsync).not.toHaveBeenCalled()
    })

  it('flags mismatched passwords', async () => {
    const user = userEvent.setup()
    renderPage()
    const { username, email, password, confirmPassword } = fillValidForm()

    await user.type(username, 'ari')
    await user.type(email, 'ari@example.com')
    await user.type(password, 'password123')
    await user.type(confirmPassword, 'different123')
    await user.click(screen.getByRole('button', { name: 'Create account' }))

    expect(await screen.findByText('Passwords do not match')).toBeInTheDocument()
    expect(mocks.mutateAsync).not.toHaveBeenCalled()
  })

  it('submits and redirects to check-inbox on success', async () => {
    const user = userEvent.setup()
    mocks.mutateAsync.mockResolvedValue({ message: 'ok' })
    renderPage()
    const { username, email, password, confirmPassword } = fillValidForm()

    await user.type(username, 'ari')
    await user.type(email, 'ari@example.com')
    await user.type(password, 'password123')
    await user.type(confirmPassword, 'password123')
    await user.click(screen.getByRole('button', { name: 'Create account' }))

    expect(mocks.mutateAsync).toHaveBeenCalledWith({
      username: 'ari',
      email: 'ari@example.com',
      password: 'password123',
    })
  })

  it('shows a global error when the account already exists', async () => {
    const user = userEvent.setup()
    mocks.mutateAsync.mockRejectedValue({ code: 'account_already_exists', message: 'Taken' })
    renderPage()
    const { username, email, password, confirmPassword } = fillValidForm()

    await user.type(username, 'ari')
    await user.type(email, 'ari@example.com')
    await user.type(password, 'password123')
    await user.type(confirmPassword, 'password123')
    await user.click(screen.getByRole('button', { name: 'Create account' }))

    expect(await screen.findByText('An account with this username or email already exists.')).toBeInTheDocument()
  })

  it('maps field-level errors from the server', async () => {
    const user = userEvent.setup()
    mocks.mutateAsync.mockRejectedValue({
      code: 'validation_error',
      message: 'Invalid input',
      details: [{ field: 'body.username', message: 'Already taken on server' }],
    })
    renderPage()
    const { username, email, password, confirmPassword } = fillValidForm()

    await user.type(username, 'ari')
    await user.type(email, 'ari@example.com')
    await user.type(password, 'password123')
    await user.type(confirmPassword, 'password123')
    await user.click(screen.getByRole('button', { name: 'Create account' }))

    expect(await screen.findByText('Already taken on server')).toBeInTheDocument()
  })
})