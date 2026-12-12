import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useSearchParams } from 'react-router'
import { useQueryClient } from '@tanstack/react-query'
import QueryState from '../components/QueryState'
import FormError from '../components/FormError'
import { useServices } from '../hooks/useServices'
import { useSubscriptions } from '../hooks/useSubscriptions'
import { apiClient } from '../api/client'
import './ServicesPage.css'

export default function ServicesPage() {
    const { data, isPending, error } = useServices()
    const { data: subscriptions } = useSubscriptions()
    const { t } = useTranslation()
    const queryClient = useQueryClient()
    const [searchParams, setSearchParams] = useSearchParams()
    // Read once on mount: the OAuth callback redirects to /services?connected=<service_id>
    const [justConnected] = useState(() => searchParams.get('connected'))
    const [actionError, setActionError] = useState<string | null>(null)

    useEffect(() => {
        if (searchParams.has('connected')) {
            const next = new URLSearchParams(searchParams)
            next.delete('connected')
            setSearchParams(next, { replace: true })
        }
    }, [searchParams, setSearchParams])

    async function handleConnect(serviceId: string) {
        setActionError(null)
        const { data, error } = await apiClient.GET('/api/v1/subscriptions/{service_id}/authorize', {
            params: {
                path: { service_id: serviceId },
                query: { client: 'web', format: 'json' },
            },
        })
        if (error) {
            setActionError(t('services.connectError', { service: serviceId }))
            return
        }

        // The OpenAPI schema only declares the 307 redirect, not the format=json response
        const { url } = data as unknown as { url: string }
        window.location.assign(url)
    }

    async function handleDisconnect(serviceId: string) {
        setActionError(null)
        const { error } = await apiClient.DELETE('/api/v1/subscriptions/{service_id}', {
            params: {
                path: { service_id: serviceId },
            },
        })
        if (error) {
            setActionError(t('services.disconnectError', { service: serviceId }))
            return
        }
        await queryClient.invalidateQueries({ queryKey: ['subscriptions'] })
    }

    return (
        <>
            <h1>{t('pages.services')}</h1>
            {justConnected && (
                <p role="status" className="services-notice">
                    {t('services.connectSuccess', { service: justConnected })}
                </p>
            )}
            {actionError && <FormError>{actionError}</FormError>}
            <QueryState isPending={isPending} error={error} data={data}>
                {(services) => (
                    <ul className="services-grid">
                        {services.map((s) => {
                            const subscription = subscriptions?.find((sub) => sub.service_id === s.id)
                            const connected = subscription?.connected ?? false

                            return (
                                <li key={s.id} className="service-card">
                                    <h2 className="service-card-title">{s.name}</h2>

                                    {s.requires_oauth ? (
                                        <span className={`service-status ${connected ? 'service-status--connected' : ''}`}>
                                            {connected ? t('services.connected') : t('services.notConnected')}
                                        </span>
                                    ) : (
                                        <span className="service-status">{t('services.noConnectionNeeded')}</span>
                                    )}

                                    <p className="service-card-meta">
                                        {t('services.counts', { actions: s.actions.length, reactions: s.reactions.length })}
                                    </p>

                                    {s.requires_oauth && !connected && (
                                        <button type="button" className="service-card-action" onClick={() => handleConnect(s.id)}>
                                            {t('services.connect')}
                                        </button>
                                    )}
                                    {s.requires_oauth && connected && (
                                        <button
                                            type="button"
                                            className="service-card-action service-card-action--secondary"
                                            onClick={() => handleDisconnect(s.id)}
                                        >
                                            {t('services.disconnect')}
                                        </button>
                                    )}
                                </li>
                            )
                        })}
                    </ul>
                )}
            </QueryState>
        </>
    )
}
