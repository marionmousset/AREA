import { render, screen } from '@testing-library/react'
import { beforeAll, describe, expect, it } from 'vitest'
import i18n from '../i18n'
import NotFoundPage from './NotFoundPage'

describe('NotFoundPage', () => {
  beforeAll(async () => {
    await i18n.changeLanguage('en')
  })

  it('renders a not found heading', () => {
    render(<NotFoundPage />)
    expect(screen.getByRole('heading')).toBeInTheDocument()
  })
})