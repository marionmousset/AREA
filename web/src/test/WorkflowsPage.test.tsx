import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import i18n from '../i18n'
import WorkflowsPage from '../pages/WorkflowsPage'

const mocks = vi.hoisted(() => ({
    workflows: [] as { id: string; name: string; enabled: boolean; created_at: string }[],
    PATCH: vi.fn(),
    DELETE: vi.fn(),
}))

vi.mock('../hooks/useWorkflows', () => ({
    useWorkflows: () => ({ data: mocks.workflows, isPending: false, error: null }),
}))

vi.mock('../api/client', () => ({
    apiClient: { PATCH: mocks.PATCH, DELETE: mocks.DELETE },
}))

function renderPage() {
    return render(
        <QueryClientProvider client={new QueryClient()}>
            <MemoryRouter>
                <WorkflowsPage />
            </MemoryRouter>
        </QueryClientProvider>,
    )
}

describe('WorkflowsPage', () => {
    beforeAll(async () => {
        await i18n.changeLanguage('en')
    })

    afterEach(() => {
        cleanup()
    })

    beforeEach(() => {
        mocks.workflows = [
            { id: 'wf-1', name: 'Mail to calendar', enabled: true, created_at: '2026-12-01T10:00:00Z' },
        ]
        mocks.PATCH.mockReset().mockResolvedValue({ data: {}, error: undefined })
        mocks.DELETE.mockReset().mockResolvedValue({ error: undefined })
    })

    it('lists the workflows with a link to the builder', () => {
        renderPage()

        expect(screen.getByRole('link', { name: 'Mail to calendar' })).toHaveAttribute('href', '/workflows/wf-1')
        expect(screen.getByText('Enabled')).toBeInTheDocument()
    })

    it('shows an empty state when there is no workflow', () => {
        mocks.workflows = []
        renderPage()

        expect(screen.getByText('No workflows yet.')).toBeInTheDocument()
    })

    it('disables an enabled workflow', async () => {
        const user = userEvent.setup()
        renderPage()

        await user.click(screen.getByRole('button', { name: 'Disable' }))

        expect(mocks.PATCH).toHaveBeenCalledWith('/api/v1/workflows/{workflow_id}', {
            params: { path: { workflow_id: 'wf-1' } },
            body: { enabled: false },
        })
    })

    it('deletes a workflow after confirmation', async () => {
        const user = userEvent.setup()
        renderPage()

        await user.click(screen.getByRole('button', { name: 'Delete workflow' }))
        await user.click(screen.getByRole('button', { name: 'Delete' }))

        expect(mocks.DELETE).toHaveBeenCalledWith('/api/v1/workflows/{workflow_id}', {
            params: { path: { workflow_id: 'wf-1' } },
        })
    })

    it('shows an error when the update fails', async () => {
        const user = userEvent.setup()
        mocks.PATCH.mockResolvedValue({ data: undefined, error: { code: 'workflow_not_found' } })
        renderPage()

        await user.click(screen.getByRole('button', { name: 'Disable' }))

        expect(await screen.findByRole('alert')).toHaveTextContent('Could not update the workflow.')
    })
})
