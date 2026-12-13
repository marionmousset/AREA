import { render, screen } from '@testing-library/react'
import { beforeAll, describe, expect, it } from 'vitest'
import i18n from '../i18n'
import QueryState from './QueryState'

describe('QueryState', () => {
  beforeAll(async () => {
    await i18n.changeLanguage('en')
  })

  it('shows a loading status while pending', () => {
    render(
      <QueryState isPending error={null} data={undefined}>
        {() => <p>content</p>}
      </QueryState>,
    )
    expect(screen.getByRole('status')).toHaveTextContent('Loading')
  })

  it('shows an alert on error', () => {
    render(
      <QueryState isPending={false} error={new Error('boom')} data={undefined}>
        {() => <p>content</p>}
      </QueryState>,
    )
    expect(screen.getByRole('alert')).toHaveTextContent('boom')
  })

  it('renders children once data is available', () => {
    render(
      <QueryState isPending={false} error={null} data={{ value: 'ok' }}>
        {(data) => <p>{data.value}</p>}
      </QueryState>,
    )
    expect(screen.getByText('ok')).toBeInTheDocument()
  })
})