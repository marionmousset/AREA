import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import i18n from '../i18n'
import ServicesPage from './ServicesPage'

const mocks = vi.hoisted(() => ({
  subscriptions: [] as { service_id: string; connected: boolean }[],
  GET: vi.fn(),
  DELETE: vi.fn(),
}))

vi.mock('../hooks/useServices', () => ({
  useServices: () => ({
    data: [
      { id: 'gmail', name: 'gmail', requires_oauth: true, actions: [], reactions: [] },
      { id: 'weather', name: 'weather', requires_oauth: false, actions: [], reactions: [] },
    ],
    isPending: false,
    error: null,
  }),
}))

vi.mock('../hooks/useSubscriptions', () => ({
  useSubscriptions: () => ({ data: mocks.subscriptions }),
}))

vi.mock('../api/client', () => ({
  apiClient: { GET: mocks.GET, DELETE: mocks.DELETE },
}))

function renderPage(initialEntry = '/services') {
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={[initialEntry]}>
        <ServicesPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('ServicesPage', () => {
  beforeAll(async () => {
    await i18n.changeLanguage('en')
  })

  // Vitest has no globals here, so Testing Library does not unmount between tests on its own
  afterEach(() => {
    cleanup()
  })

  beforeEach(() => {
    mocks.subscriptions = []
    mocks.GET.mockReset()
    mocks.DELETE.mockReset()
  })

  it('shows Connect for an OAuth service that is not connected', () => {
    renderPage()

    expect(screen.getByText('Not connected')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Connect' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Disconnect' })).not.toBeInTheDocument()
  })

  it('shows Disconnect for an OAuth service that is connected', () => {
    mocks.subscriptions = [{ service_id: 'gmail', connected: true }]
    renderPage()

    expect(screen.getByText('Connected')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Disconnect' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Connect' })).not.toBeInTheDocument()
  })

  it('shows no button for a service without OAuth', () => {
    renderPage()

    expect(screen.getByText('No connection needed')).toBeInTheDocument()
    expect(screen.getAllByRole('button')).toHaveLength(1)
  })

  it('shows a success message after the OAuth callback', () => {
    renderPage('/services?connected=gmail')

    expect(screen.getByRole('status')).toHaveTextContent('gmail is now connected.')
  })

  it('shows an error when the connection cannot start', async () => {
    const user = userEvent.setup()
    mocks.GET.mockResolvedValue({ data: undefined, error: { code: 'oauth_not_configured' } })
    renderPage()

    await user.click(screen.getByRole('button', { name: 'Connect' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Could not connect gmail.')
  })
})
