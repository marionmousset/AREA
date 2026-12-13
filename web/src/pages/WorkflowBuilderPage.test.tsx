import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { beforeAll, describe, expect, it } from 'vitest'
import i18n from '../i18n'
import WorkflowBuilderPage from './WorkflowBuilderPage'

describe('WorkflowBuilderPage', () => {
  beforeAll(async () => {
    await i18n.changeLanguage('en')
  })

  it('reads the workflow id from the URL', () => {
    render(
      <MemoryRouter initialEntries={['/workflows/wf-42']}>
        <Routes>
          <Route path="/workflows/:id" element={<WorkflowBuilderPage />} />
        </Routes>
      </MemoryRouter>,
    )
    expect(screen.getByRole('heading')).toHaveTextContent('wf-42')
  })
})