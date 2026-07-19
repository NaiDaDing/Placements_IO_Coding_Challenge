export interface PaginatedResponse<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export interface CampaignRef {
  id: number
  name: string
  created_at: string
  updated_at: string
}

export interface Campaign extends CampaignRef {
  line_item_count: number
  total_booked_amount: string
  total_actual_amount: string
}

export interface LineItem {
  id: number
  campaign: number
  campaign_name: string
  name: string
  booked_amount: string
  created_at: string
  updated_at: string
}

export interface InvoiceSummary {
  id: number
  invoice_number: string
  campaign: CampaignRef
  total_amount: string
  created_at: string
  updated_at: string
}

export interface InvoiceLine {
  id: number
  line_item: LineItem
  actual_amount: string
  adjustment: string
  final_amount: string
  created_at: string
  updated_at: string
}

export interface InvoiceDetail extends InvoiceSummary {
  lines: InvoiceLine[]
  total_actual_amount: string
  total_adjustment: string
}

export type ChangeValue = string | number | boolean | null

export interface ChangeLogEntry {
  id: number
  created_at: string
  changes: Record<string, { old: ChangeValue; new: ChangeValue }>
}

export interface ListParams {
  page?: number
  search?: string
  ordering?: string
  campaign?: number
}
