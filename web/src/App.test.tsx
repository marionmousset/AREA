import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { QueryClientProvider, QueryClient } from '@tanstack/react-query'
import { beforeAll, describe, expect, it } from 'vitest'
import { AuthProvider } from './context/AuthContext'
import i18n from './i18n'
import App from './App'

describe('App', () => {
  beforeAll(async () => {
    await i18n.changeLanguage('en')
  })

  it('renders the login page without crashing', () => {
    const queryClient = new QueryClient()

    render(
      <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <MemoryRouter initialEntries={['/login']}>
          <App />
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>
    )
    expect(screen.getByRole('heading', { name: 'Login' })).toBeInTheDocument()
  })
})