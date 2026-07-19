import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from '../App'
import type { InvoiceDetail } from '../types/billing'
import { renderWithProviders } from '../test/render'

const invoice: InvoiceDetail = {
  id: 1,
  invoice_number: 'INV-000010-001',
  campaign: {
    id: 10,
    name: 'Summer Campaign',
    created_at: '2026-07-01T00:00:00Z',
    updated_at: '2026-07-02T00:00:00Z',
  },
  lines: [
    {
      id: 7,
      line_item: {
        id: 101,
        campaign: 10,
        campaign_name: 'Summer Campaign',
        name: 'Homepage Display',
        booked_amount: '1000.00',
        created_at: '2026-07-01T00:00:00Z',
        updated_at: '2026-07-02T00:00:00Z',
      },
      actual_amount: '900.00',
      adjustment: '-25.50',
      final_amount: '874.50',
      created_at: '2026-07-01T00:00:00Z',
      updated_at: '2026-07-02T00:00:00Z',
    },
  ],
  total_actual_amount: '900.00',
  total_adjustment: '-25.50',
  total_amount: '874.50',
  created_at: '2026-07-01T00:00:00Z',
  updated_at: '2026-07-02T00:00:00Z',
}

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('InvoiceDetailPage', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('shows the financial hierarchy and updates an adjustment inline', async () => {
    const updatedInvoice: InvoiceDetail = {
      ...invoice,
      lines: [{ ...invoice.lines[0], adjustment: '25.25', final_amount: '925.25' }],
      total_adjustment: '25.25',
      total_amount: '925.25',
    }
    let invoiceReads = 0
    const fetchMock = vi.fn().mockImplementation((_, options?: RequestInit) => {
      if (options?.method === 'PATCH') {
        return Promise.resolve(jsonResponse({ adjustment: '25.25' }))
      }

      invoiceReads += 1
      return Promise.resolve(jsonResponse(invoiceReads === 1 ? invoice : updatedInvoice))
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderWithProviders(<App />, '/invoices/1')

    expect(await screen.findByRole('heading', { name: 'INV-000010-001' })).toBeInTheDocument()
    expect(screen.getAllByText('$874.50').length).toBeGreaterThan(0)

    await user.click(screen.getByRole('button', { name: 'Edit' }))
    const input = screen.getByRole('textbox', { name: 'Adjustment for Homepage Display' })
    await user.clear(input)
    await user.type(input, '25.25')
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByText('Saved')).toBeInTheDocument()
    await waitFor(() => expect(screen.getAllByText('$925.25').length).toBeGreaterThan(0))
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/invoice-lines/7/adjustment/',
      expect.objectContaining({
        method: 'PATCH',
        body: JSON.stringify({ adjustment: '25.25' }),
      }),
    )
  })

  it('shows API validation errors beside the edited adjustment', async () => {
    const fetchMock = vi.fn().mockImplementation((_, options?: RequestInit) => {
      if (options?.method === 'PATCH') {
        return Promise.resolve(
          jsonResponse({ adjustment: ['Ensure that there are no more than 19 digits in total.'] }, 400),
        )
      }
      return Promise.resolve(jsonResponse(invoice))
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderWithProviders(<App />, '/invoices/1')
    await screen.findByRole('heading', { name: 'INV-000010-001' })
    await user.click(screen.getByRole('button', { name: 'Edit' }))
    const input = screen.getByRole('textbox', { name: 'Adjustment for Homepage Display' })
    await user.clear(input)
    await user.type(input, '99999999999999999999')
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(
      await screen.findByText('Ensure that there are no more than 19 digits in total.'),
    ).toBeInTheDocument()
  })

  it('loads and displays an invoice line change history on demand', async () => {
    const history = {
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id: 12,
          created_at: '2026-07-19T08:30:00Z',
          changes: {
            adjustment: { old: '-25.50', new: '25.25' },
          },
        },
      ],
    }
    const fetchMock = vi.fn().mockImplementation((input: string) => {
      if (input.includes('/change-history/')) {
        return Promise.resolve(jsonResponse(history))
      }
      return Promise.resolve(jsonResponse(invoice))
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderWithProviders(<App />, '/invoices/1')
    await screen.findByRole('heading', { name: 'INV-000010-001' })

    expect(fetchMock).not.toHaveBeenCalledWith(
      '/api/invoice-lines/7/change-history/?page=1',
      expect.anything(),
    )

    const historyButton = screen.getByRole('button', { name: 'History' })
    expect(historyButton).toHaveAttribute('aria-expanded', 'false')
    await user.click(historyButton)

    const historyPanel = await screen.findByRole('region', {
      name: 'Change history for Homepage Display',
    })
    expect(historyButton).toHaveAttribute('aria-expanded', 'true')
    expect(within(historyPanel).getByText('Adjustment')).toBeInTheDocument()
    expect(within(historyPanel).getByText('-$25.50')).toBeInTheDocument()
    expect(within(historyPanel).getByText('$25.25')).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/invoice-lines/7/change-history/?page=1',
      expect.objectContaining({ headers: expect.objectContaining({ Accept: 'application/json' }) }),
    )
  })

  it('shows an empty state when no changes have been recorded', async () => {
    const fetchMock = vi.fn().mockImplementation((input: string) => {
      if (input.includes('/change-history/')) {
        return Promise.resolve(
          jsonResponse({ count: 0, next: null, previous: null, results: [] }),
        )
      }
      return Promise.resolve(jsonResponse(invoice))
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderWithProviders(<App />, '/invoices/1')
    await screen.findByRole('heading', { name: 'INV-000010-001' })
    await user.click(screen.getByRole('button', { name: 'History' }))

    expect(await screen.findByText('No changes recorded yet.')).toBeInTheDocument()
  })
})
