import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeAll, describe, expect, it } from 'vitest'
import i18n from '../i18n'
import ConfirmDeleteDialog from './ConfirmDeleteDialog'

describe('ConfirmDeleteDialog', () => {
  beforeAll(async () => {
    await i18n.changeLanguage('en')
  })

  it('opens with an accessible name and closes on Escape', async () => {
    const user = userEvent.setup()
    render(<ConfirmDeleteDialog onConfirm={() => {}} />)

    await user.click(screen.getByRole('button', { name: 'Delete workflow' }))
    expect(screen.getByRole('dialog', { name: 'Delete this workflow?' })).toBeInTheDocument()

    await user.keyboard('{Escape}')
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })
})