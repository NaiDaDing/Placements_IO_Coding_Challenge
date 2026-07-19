import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { VarianceBadge } from './VarianceBadge'

describe('VarianceBadge', () => {
  it('uses the neutral tone at the five-percent threshold', () => {
    render(<VarianceBadge booked="100.00" actual="105.00" />)

    expect(screen.getByText('+5.0%')).toHaveClass('variance-neutral')
  })

  it('distinguishes material over- and under-delivery', () => {
    const { rerender } = render(<VarianceBadge booked="100.00" actual="110.00" />)
    expect(screen.getByText('+10.0%')).toHaveClass('variance-over')

    rerender(<VarianceBadge booked="100.00" actual="90.00" />)
    expect(screen.getByText('-10.0%')).toHaveClass('variance-under')
  })

  it('shows an unavailable value when both amounts are zero', () => {
    render(<VarianceBadge booked="0.00" actual="0.00" />)

    expect(screen.getByText('—')).toHaveClass('variance-neutral')
  })

  it('flags delivery without a booked amount as unbooked', () => {
    render(<VarianceBadge booked="0.00" actual="500.00" />)

    expect(screen.getByText('Unbooked')).toHaveClass('variance-over')
  })
})
