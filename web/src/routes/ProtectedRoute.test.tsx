import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { describe, expect, it, vi } from 'vitest'
import ProtectedRoute from './ProtectedRoute'

const mocks = vi.hoisted(() => ({ isAuthenticated: false }))
vi.mock('../hooks/useAuth', () => ({
  useAuth: () => ({ isAuthenticated: mocks.isAuthenticated }),
}))

function renderWithAuth(isAuthenticated: boolean) {
  mocks.isAuthenticated = isAuthenticated
  return render(
    <MemoryRouter initialEntries={['/workflows']}>
      <Routes>
        <Route path="/login" element={<p>Login page</p>} />
        <Route element={<ProtectedRoute />}>
          <Route path="/workflows" element={<p>Workflows page</p>} />
        </Route>
      </Routes>
    </MemoryRouter>,
  )
}

describe('ProtectedRoute', () => {
  it('redirects to /login when not authenticated', () => {
    renderWithAuth(false)
    expect(screen.getByText('Login page')).toBeInTheDocument()
  })

  it('renders the protected content when authenticated', () => {
    renderWithAuth(true)
    expect(screen.getByText('Workflows page')).toBeInTheDocument()
  })
})