import { apiRequest } from './client'
import type {
  Campaign,
  ChangeLogEntry,
  InvoiceDetail,
  InvoiceSummary,
  LineItem,
  ListParams,
  PaginatedResponse,
} from '../types/billing'

function toQueryString(params: ListParams = {}) {
  const searchParams = new URLSearchParams()

  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== '') {
      searchParams.set(key, String(value))
    }
  })

  const query = searchParams.toString()
  return query ? `?${query}` : ''
}

export const billingApi = {
  getCampaigns: (params?: ListParams) =>
    apiRequest<PaginatedResponse<Campaign>>(`/campaigns/${toQueryString(params)}`),

  getCampaign: (id: number) => apiRequest<Campaign>(`/campaigns/${id}/`),

  getLineItems: (params?: ListParams) =>
    apiRequest<PaginatedResponse<LineItem>>(`/line-items/${toQueryString(params)}`),

  getLineItem: (id: number) => apiRequest<LineItem>(`/line-items/${id}/`),

  getInvoices: (params?: ListParams) =>
    apiRequest<PaginatedResponse<InvoiceSummary>>(`/invoices/${toQueryString(params)}`),

  getInvoice: (id: number) => apiRequest<InvoiceDetail>(`/invoices/${id}/`),

  getInvoiceLineHistory: (invoiceLineId: number, page = 1) =>
    apiRequest<PaginatedResponse<ChangeLogEntry>>(
      `/invoice-lines/${invoiceLineId}/change-history/?page=${page}`,
    ),

  updateAdjustment: (invoiceLineId: number, adjustment: string) =>
    apiRequest<{ adjustment: string }>(
      `/invoice-lines/${invoiceLineId}/adjustment/`,
      {
        method: 'PATCH',
        body: JSON.stringify({ adjustment }),
      },
    ),
}
