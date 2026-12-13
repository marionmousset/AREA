import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router'
import { beforeAll, describe, expect, it, vi } from 'vitest'
import i18n from '../i18n'
import LoginSuccessPage from './LoginSuccessPage'

const mocks = vi.hoisted(() => ({ setAuthenticated: vi.fn() }))
vi.mock('../hooks/useAuth', () => ({
  useAuth: () => ({ setAuthenticated: mocks.setAuthenticated }),
}))

describe('LoginSuccessPage', () => {
  beforeAll(async () => {
    await i18n.changeLanguage('en')
  })

  it('marks the session as authenticated on mount', () => {
    render(
      <MemoryRouter initialEntries={['/login-success']}>
        <LoginSuccessPage />
      </MemoryRouter>,
    )
    expect(mocks.setAuthenticated).toHaveBeenCalledWith(true)
  })

  it('navigates to /workflows on click', async () => {
    const user = userEvent.setup()
    render(
      <MemoryRouter initialEntries={['/login-success']}>
        <Routes>
          <Route path="/login-success" element={<LoginSuccessPage />} />
          <Route path="/workflows" element={<p>Workflows page</p>} />
        </Routes>
      </MemoryRouter>,
    )

    await user.click(screen.getByRole('button', { name: 'Go to my workflows' }))

    expect(screen.getByText('Workflows page')).toBeInTheDocument()
  })
})