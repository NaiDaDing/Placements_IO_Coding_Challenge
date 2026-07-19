import { describe, expect, it } from 'vitest'
import { formatPercent, variancePercent } from './format'

describe('variancePercent', () => {
  it('calculates over- and under-delivery from numeric strings', () => {
    expect(variancePercent('1000.00', '1100.00')).toBe(10)
    expect(variancePercent('1000.00', '900.00')).toBe(-10)
  })

  it('returns null when no booked amount exists', () => {
    expect(variancePercent('0.00', '0.00')).toBeNull()
    expect(variancePercent('0.00', '500.00')).toBeNull()
  })
})

describe('formatPercent', () => {
  it('formats the sign and one decimal place', () => {
    expect(formatPercent(10)).toBe('+10.0%')
    expect(formatPercent(-4.25)).toBe('-4.3%')
    expect(formatPercent(0)).toBe('0.0%')
  })
})
