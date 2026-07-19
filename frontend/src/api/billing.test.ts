import { afterEach, describe, expect, it, vi } from 'vitest'
import { billingApi } from './billing'

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('billingApi', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('builds list query parameters', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({ count: 0, next: null, previous: null, results: [] }),
    )
    vi.stubGlobal('fetch', fetchMock)

    await billingApi.getLineItems({ page: 2, search: 'display', campaign: 10 })

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/line-items/?page=2&search=display&campaign=10',
      expect.objectContaining({ headers: expect.objectContaining({ Accept: 'application/json' }) }),
    )
  })

  it('sends adjustment updates as JSON patches', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ adjustment: '25.50' }))
    vi.stubGlobal('fetch', fetchMock)

    await billingApi.updateAdjustment(7, '25.50')

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/invoice-lines/7/adjustment/',
      expect.objectContaining({
        method: 'PATCH',
        body: JSON.stringify({ adjustment: '25.50' }),
      }),
    )
  })

  it('requests change history for an invoice line', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({ count: 0, next: null, previous: null, results: [] }),
    )
    vi.stubGlobal('fetch', fetchMock)

    await billingApi.getInvoiceLineHistory(7)

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/invoice-lines/7/change-history/?page=1',
      expect.objectContaining({ headers: expect.objectContaining({ Accept: 'application/json' }) }),
    )
  })
})
