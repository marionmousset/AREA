import { describe, expect, it } from 'vitest'
import { asApiError } from './useRegister'

describe('asApiError', () => {
  it('recognizes a shaped API error', () => {
    const error = { code: 'invalid_credentials', message: 'Wrong password' }
    expect(asApiError(error)).toEqual(error)
  })

  it('returns null for a network error', () => {
    expect(asApiError(new TypeError('Failed to fetch'))).toBeNull()
  })

  it('returns null for a non-object value', () => {
    expect(asApiError('plain string')).toBeNull()
    expect(asApiError(null)).toBeNull()
  })
})