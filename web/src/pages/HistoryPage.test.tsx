import { render, screen } from '@testing-library/react'
import { beforeAll, describe, expect, it } from 'vitest'
import i18n from '../i18n'
import HistoryPage from './HistoryPage'

describe('HistoryPage', () => {
  beforeAll(async () => {
    await i18n.changeLanguage('en')
  })

  it('renders a heading', () => {
    render(<HistoryPage />)
    expect(screen.getByRole('heading')).toBeInTheDocument()
  })
})