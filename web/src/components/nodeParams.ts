export interface ParamsSchema {
    properties?: Record<string, PropertySchema>
    required?: string[]
}

interface PropertySchema {
    type?: string
    anyOf?: { type?: string }[]
    title?: string
    description?: string
    default?: unknown
}

export type FieldKind = 'string' | 'number' | 'boolean'
export type ParamValues = Record<string, string | boolean>

export function fieldKind(property: PropertySchema): FieldKind {
    const type = property.type ?? property.anyOf?.find((option) => option.type !== 'null')?.type
    if (type === 'number' || type === 'integer') return 'number'
    if (type === 'boolean') return 'boolean'
    return 'string'
}

export function defaultValues(schema: ParamsSchema): ParamValues {
    const values: ParamValues = {}
    for (const [key, property] of Object.entries(schema.properties ?? {})) {
        if (fieldKind(property) === 'boolean') values[key] = property.default === true
        else values[key] = property.default == null ? '' : String(property.default)
    }
    return values
}

export function toParams(schema: ParamsSchema, values: ParamValues): Record<string, unknown> {
    const params: Record<string, unknown> = {}
    for (const [key, property] of Object.entries(schema.properties ?? {})) {
        const value = values[key]
        if (typeof value === 'boolean') params[key] = value
        else if (value === undefined || value === '') continue
        else if (fieldKind(property) === 'number') params[key] = Number(value)
        else params[key] = value
    }
    return params
}
