import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import { useTranslation } from 'react-i18next'
import { useQueryClient } from '@tanstack/react-query'
import QueryState from '../components/QueryState'
import NodeParamsFields from '../components/NodeParamsFields'
import { defaultValues, toParams, type ParamValues, type ParamsSchema } from '../components/nodeParams'
import { useServices } from '../hooks/useServices'
import { apiClient } from '../api/client'
import './WorkflowCreatePage.css'

interface NodeDescriptor {
    id: string
    description: string
    params: Record<string, unknown>
    outputs: string[]
}

interface ReactionDraft {
    key: string
    type: string
    values: ParamValues
}

export default function WorkflowCreatePage() {
    const { data, isPending, error } = useServices()
    const { t } = useTranslation()
    const navigate = useNavigate()
    const queryClient = useQueryClient()

    const [name, setName] = useState('')
    const [triggerType, setTriggerType] = useState('')
    const [triggerValues, setTriggerValues] = useState<ParamValues>({})
    const [reactions, setReactions] = useState<ReactionDraft[]>([])
    const [formErrors, setFormErrors] = useState<string[]>([])
    const [submitting, setSubmitting] = useState(false)

    const services = data ?? []
    const actions = services.flatMap((s) => s.actions)
    const reactionNodes = services.flatMap((s) => s.reactions)

    function findNode(nodes: NodeDescriptor[], type: string) {
        return nodes.find((node) => node.id === type)
    }

    function schemaOf(node: NodeDescriptor | undefined): ParamsSchema {
        return (node?.params ?? {}) as ParamsSchema
    }

    function handleTriggerChange(type: string) {
        setTriggerType(type)
        setTriggerValues(defaultValues(schemaOf(findNode(actions, type))))
    }

    function addReaction() {
        setReactions([...reactions, { key: crypto.randomUUID(), type: '', values: {} }])
    }

    function updateReaction(key: string, changes: Partial<ReactionDraft>) {
        setReactions(reactions.map((r) => (r.key === key ? { ...r, ...changes } : r)))
    }

    function removeReaction(key: string) {
        setReactions(reactions.filter((r) => r.key !== key))
    }

    function validate(): string[] {
        const errors: string[] = []
        if (!name.trim()) errors.push(t('workflows.create.errors.nameRequired'))
        if (!triggerType) errors.push(t('workflows.create.errors.triggerRequired'))
        if (reactions.length === 0 || reactions.some((r) => !r.type)) {
            errors.push(t('workflows.create.errors.reactionRequired'))
        }
        return errors
    }

    async function handleSubmit(event: FormEvent) {
        event.preventDefault()
        const errors = validate()
        setFormErrors(errors)
        if (errors.length > 0) return

        setSubmitting(true)
        const { error } = await apiClient.POST('/api/v1/workflows', {
            body: {
                name: name.trim(),
                enabled: true,
                definition: {
                    trigger: {
                        id: 'trigger',
                        type: triggerType,
                        params: toParams(schemaOf(findNode(actions, triggerType)), triggerValues),
                    },
                    reactions: reactions.map((r) => ({
                        type: r.type,
                        params: toParams(schemaOf(findNode(reactionNodes, r.type)), r.values),
                    })),
                },
            },
        })
        setSubmitting(false)

        if (error) {
            const details = error.details ?? []
            setFormErrors(
                details.length > 0
                    ? details.map((d) => `${d.field}: ${d.message}`)
                    : [t('workflows.create.errors.generic')],
            )
            return
        }

        await queryClient.invalidateQueries({ queryKey: ['workflows'] })
        navigate('/workflows')
    }

    const trigger = findNode(actions, triggerType)

    return (
        <>
            <h1>{t('workflows.create.title')}</h1>
            <QueryState isPending={isPending} error={error} data={data}>
                {(catalog) => (
                    <form className="workflow-form" onSubmit={handleSubmit} noValidate>
                        <div className="workflow-form-field">
                            <label htmlFor="workflow-name">{t('workflows.create.name')}</label>
                            <input
                                id="workflow-name"
                                type="text"
                                maxLength={100}
                                value={name}
                                onChange={(event) => setName(event.target.value)}
                            />
                        </div>

                        <fieldset className="workflow-form-section">
                            <legend>{t('workflows.create.trigger')}</legend>
                            <label htmlFor="trigger-type">{t('workflows.create.triggerType')}</label>
                            <select id="trigger-type" value={triggerType} onChange={(event) => handleTriggerChange(event.target.value)}>
                                <option value="">{t('workflows.create.choose')}</option>
                                {catalog
                                    .filter((s) => s.actions.length > 0)
                                    .map((s) => (
                                        <optgroup key={s.id} label={s.name}>
                                            {s.actions.map((node) => (
                                                <option key={node.id} value={node.id}>
                                                    {node.description}
                                                </option>
                                            ))}
                                        </optgroup>
                                    ))}
                            </select>
                            {trigger && (
                                <NodeParamsFields
                                    idPrefix="trigger"
                                    schema={schemaOf(trigger)}
                                    values={triggerValues}
                                    onChange={setTriggerValues}
                                />
                            )}
                        </fieldset>

                        <fieldset className="workflow-form-section">
                            <legend>{t('workflows.create.reactions')}</legend>

                            {trigger && trigger.outputs.length > 0 && (
                                <p className="workflow-form-variables">
                                    {t('workflows.create.variables')}{' '}
                                    {trigger.outputs.map((output) => (
                                        <code key={output}>{`{{ trigger.${output} }}`}</code>
                                    ))}
                                </p>
                            )}

                            {reactions.map((r, index) => {
                                const node = findNode(reactionNodes, r.type)
                                const selectId = `reaction-${r.key}-type`
                                return (
                                    <div key={r.key} className="workflow-form-reaction">
                                        <label htmlFor={selectId}>{t('workflows.create.reaction', { n: index + 1 })}</label>
                                        <select
                                            id={selectId}
                                            value={r.type}
                                            onChange={(event) =>
                                                updateReaction(r.key, {
                                                    type: event.target.value,
                                                    values: defaultValues(schemaOf(findNode(reactionNodes, event.target.value))),
                                                })
                                            }
                                        >
                                            <option value="">{t('workflows.create.choose')}</option>
                                            {catalog
                                                .filter((s) => s.reactions.length > 0)
                                                .map((s) => (
                                                    <optgroup key={s.id} label={s.name}>
                                                        {s.reactions.map((n) => (
                                                            <option key={n.id} value={n.id}>
                                                                {n.description}
                                                            </option>
                                                        ))}
                                                    </optgroup>
                                                ))}
                                        </select>
                                        {node && (
                                            <NodeParamsFields
                                                idPrefix={`reaction-${r.key}`}
                                                schema={schemaOf(node)}
                                                values={r.values}
                                                onChange={(values) => updateReaction(r.key, { values })}
                                            />
                                        )}
                                        <button type="button" className="workflow-form-secondary" onClick={() => removeReaction(r.key)}>
                                            {t('workflows.create.removeReaction')}
                                        </button>
                                    </div>
                                )
                            })}

                            <button type="button" className="workflow-form-secondary" onClick={addReaction}>
                                {t('workflows.create.addReaction')}
                            </button>
                        </fieldset>

                        {formErrors.length > 0 && (
                            <div role="alert" className="form-error">
                                <ul className="workflow-form-errors">
                                    {formErrors.map((message) => (
                                        <li key={message}>{message}</li>
                                    ))}
                                </ul>
                            </div>
                        )}

                        <div className="workflow-form-actions">
                            <Link to="/workflows">{t('workflows.create.cancel')}</Link>
                            <button type="submit" className="workflow-form-submit" disabled={submitting}>
                                {t('workflows.create.submit')}
                            </button>
                        </div>
                    </form>
                )}
            </QueryState>
        </>
    )
}
