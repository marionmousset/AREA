import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import FormError from './FormError'

describe('FormError', () => {
  it('renders the message with an alert role', () => {
    render(<FormError id="my-error">Something is wrong</FormError>)

    const alert = screen.getByRole('alert')
    expect(alert).toHaveAttribute('id', 'my-error')
    expect(alert).toHaveTextContent('Something is wrong')
  })
})