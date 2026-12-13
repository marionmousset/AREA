import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import i18n from '../i18n'
import WorkflowCreatePage from '../pages/WorkflowCreatePage'

const mocks = vi.hoisted(() => ({ POST: vi.fn(), navigate: vi.fn() }))

vi.mock('../hooks/useServices', () => ({
    useServices: () => ({
        data: [
            {
                id: 'weather',
                name: 'weather',
                requires_oauth: false,
                actions: [
                    {
                        id: 'weather.temperature_above',
                        description: 'Temperature above a threshold',
                        params: {
                            properties: { city: { type: 'string', title: 'City' }, threshold: { type: 'number', title: 'Threshold' } },
                            required: ['city', 'threshold'],
                        },
                        outputs: ['city', 'temperature'],
                    },
                ],
                reactions: [],
            },
            {
                id: 'gmail',
                name: 'gmail',
                requires_oauth: true,
                actions: [],
                reactions: [
                    {
                        id: 'gmail.send_email',
                        description: 'Send an email',
                        params: {
                            properties: {
                                to: { type: 'string', title: 'To' },
                                subject: { type: 'string', title: 'Subject' },
                                body: { type: 'string', title: 'Body' },
                            },
                            required: ['to', 'subject', 'body'],
                        },
                        outputs: ['message_id'],
                    },
                ],
            },
        ],
        isPending: false,
        error: null,
    }),
}))

vi.mock('../api/client', () => ({ apiClient: { POST: mocks.POST } }))

vi.mock('react-router', async (importOriginal) => ({
    ...(await importOriginal<typeof import('react-router')>()),
    useNavigate: () => mocks.navigate,
}))

function renderPage() {
    return render(
        <QueryClientProvider client={new QueryClient()}>
            <MemoryRouter>
                <WorkflowCreatePage />
            </MemoryRouter>
        </QueryClientProvider>,
    )
}

describe('WorkflowCreatePage', () => {
    beforeAll(async () => {
        await i18n.changeLanguage('en')
    })

    afterEach(() => {
        cleanup()
    })

    beforeEach(() => {
        mocks.POST.mockReset().mockResolvedValue({ data: {}, error: undefined })
        mocks.navigate.mockReset()
    })

    it('creates a workflow from the form', async () => {
        const user = userEvent.setup()
        renderPage()

        await user.type(screen.getByLabelText('Name'), 'Heat alert')
        await user.selectOptions(screen.getByLabelText('When this happens'), 'weather.temperature_above')
        await user.type(screen.getByLabelText(/City/), 'Rennes')
        await user.type(screen.getByLabelText(/Threshold/), '30')

        await user.click(screen.getByRole('button', { name: 'Add a reaction' }))
        await user.selectOptions(screen.getByLabelText('Reaction 1'), 'gmail.send_email')
        await user.type(screen.getByLabelText(/To/), 'me@example.com')
        await user.type(screen.getByLabelText(/Subject/), 'Hot')
        await user.type(screen.getByLabelText(/Body/), 'It is hot')

        await user.click(screen.getByRole('button', { name: 'Create workflow' }))

        expect(mocks.POST).toHaveBeenCalledWith('/api/v1/workflows', {
            body: {
                name: 'Heat alert',
                enabled: true,
                definition: {
                    trigger: { id: 'trigger', type: 'weather.temperature_above', params: { city: 'Rennes', threshold: 30 } },
                    reactions: [{ type: 'gmail.send_email', params: { to: 'me@example.com', subject: 'Hot', body: 'It is hot' } }],
                },
            },
        })
        expect(mocks.navigate).toHaveBeenCalledWith('/workflows')
    })

    it('shows the trigger variables', async () => {
        const user = userEvent.setup()
        renderPage()

        await user.selectOptions(screen.getByLabelText('When this happens'), 'weather.temperature_above')

        expect(screen.getByText('{{ trigger.temperature }}')).toBeInTheDocument()
    })

    it('does not submit an incomplete form', async () => {
        const user = userEvent.setup()
        renderPage()

        await user.click(screen.getByRole('button', { name: 'Create workflow' }))

        expect(screen.getByRole('alert')).toHaveTextContent('Give the workflow a name.')
        expect(mocks.POST).not.toHaveBeenCalled()
    })

    it('shows the errors returned by the API', async () => {
        const user = userEvent.setup()
        mocks.POST.mockResolvedValue({
            data: undefined,
            error: {
                code: 'invalid_workflow',
                message: 'Workflow is invalid.',
                details: [{ field: 'reactions.0.params.to', message: 'Field required' }],
            },
        })
        renderPage()

        await user.type(screen.getByLabelText('Name'), 'Heat alert')
        await user.selectOptions(screen.getByLabelText('When this happens'), 'weather.temperature_above')
        await user.click(screen.getByRole('button', { name: 'Add a reaction' }))
        await user.selectOptions(screen.getByLabelText('Reaction 1'), 'gmail.send_email')
        await user.click(screen.getByRole('button', { name: 'Create workflow' }))

        expect(await screen.findByRole('alert')).toHaveTextContent('reactions.0.params.to: Field required')
        expect(mocks.navigate).not.toHaveBeenCalled()
    })
})
