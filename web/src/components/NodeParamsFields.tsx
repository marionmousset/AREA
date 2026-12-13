import { useTranslation } from 'react-i18next'
import { fieldKind, type ParamValues, type ParamsSchema } from './nodeParams'

interface Props {
    idPrefix: string
    schema: ParamsSchema
    values: ParamValues
    onChange: (values: ParamValues) => void
}

export default function NodeParamsFields({ idPrefix, schema, values, onChange }: Props) {
    const { t } = useTranslation()
    const required = schema.required ?? []

    return (
        <div className="node-params">
            {Object.entries(schema.properties ?? {}).map(([key, property]) => {
                const id = `${idPrefix}-${key}`
                const kind = fieldKind(property)
                const label = property.title ?? key
                const isRequired = required.includes(key)

                return (
                    <div key={key} className="node-param">
                        <label htmlFor={id}>
                            {label}
                            {isRequired && <span className="node-param-required"> {t('workflows.create.required')}</span>}
                        </label>
                        {kind === 'boolean' ? (
                            <input
                                id={id}
                                type="checkbox"
                                checked={values[key] === true}
                                onChange={(event) => onChange({ ...values, [key]: event.target.checked })}
                            />
                        ) : (
                            <input
                                id={id}
                                type={kind === 'number' ? 'number' : 'text'}
                                step={kind === 'number' ? 'any' : undefined}
                                value={String(values[key] ?? '')}
                                onChange={(event) => onChange({ ...values, [key]: event.target.value })}
                            />
                        )}
                        {property.description && <small className="node-param-help">{property.description}</small>}
                    </div>
                )
            })}
        </div>
    )
}
