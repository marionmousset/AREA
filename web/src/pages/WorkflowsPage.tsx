import { useState } from 'react'
import { Link } from 'react-router'
import { useTranslation } from 'react-i18next'
import { useQueryClient } from '@tanstack/react-query'
import QueryState from '../components/QueryState'
import FormError from '../components/FormError'
import ConfirmDeleteDialog from '../components/ConfirmDeleteDialog'
import { useWorkflows } from '../hooks/useWorkflows'
import { apiClient } from '../api/client'
import './WorkflowsPage.css'

export default function WorkflowsPage() {
  const { data, isPending, error } = useWorkflows()
  const { t, i18n } = useTranslation()
  const queryClient = useQueryClient()
  const [actionError, setActionError] = useState<string | null>(null)

  async function handleToggle(workflowId: string, enabled: boolean) {
    setActionError(null)
    const { error } = await apiClient.PATCH('/api/v1/workflows/{workflow_id}', {
      params: { path: { workflow_id: workflowId } },
      body: { enabled: !enabled },
    })
    if (error) {
      setActionError(t('workflows.toggleError'))
      return
    }
    await queryClient.invalidateQueries({ queryKey: ['workflows'] })
  }

  async function handleDelete(workflowId: string) {
    setActionError(null)
    const { error } = await apiClient.DELETE('/api/v1/workflows/{workflow_id}', {
      params: { path: { workflow_id: workflowId } },
    })
    if (error) {
      setActionError(t('workflows.deleteError'))
      return
    }
    await queryClient.invalidateQueries({ queryKey: ['workflows'] })
  }

  return (
      <>
        <h1>{t('pages.workflows')}</h1>
        <Link to="/workflows/new">{t('workflows.create.new')}</Link>
        {actionError && <FormError>{actionError}</FormError>}
        <QueryState isPending={isPending} error={error} data={data}>
          {(workflows) =>
              workflows.length === 0 ? (
                  <p className="workflows-empty">{t('workflows.empty')}</p>
              ) : (
                  <ul className="workflows-list">
                    {workflows.map((w) => (
                        <li key={w.id} className="workflow-card">
                          <div className="workflow-card-header">
                            <h2 className="workflow-card-title">
                              <Link to={`/workflows/${w.id}`}>{w.name}</Link>
                            </h2>
                            <span className={`workflow-status ${w.enabled ? 'workflow-status--enabled' : ''}`}>
                      {w.enabled ? t('workflows.enabled') : t('workflows.disabled')}
                    </span>
                          </div>

                          <p className="workflow-card-meta">
                            {t('workflows.createdAt', {
                              date: new Date(w.created_at).toLocaleDateString(i18n.language),
                            })}
                          </p>

                          <div className="workflow-card-actions">
                            <button
                                type="button"
                                className="workflow-card-action"
                                onClick={() => handleToggle(w.id, w.enabled)}
                            >
                              {w.enabled ? t('workflows.disable') : t('workflows.enable')}
                            </button>
                            <ConfirmDeleteDialog onConfirm={() => handleDelete(w.id)} />
                          </div>
                        </li>
                    ))}
                  </ul>
              )
          }
        </QueryState>
      </>
  )
}
