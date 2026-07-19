import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { billingApi } from '../api/billing'
import type { ChangeValue } from '../types/billing'
import { formatDateTime, formatMoney } from '../utils/format'
import { Pagination } from './Pagination'

interface ChangeHistoryRowProps {
  lineId: number
  lineItemName: string
}

const MONEY_FIELDS = new Set(['actual_amount', 'adjustment', 'booked_amount'])

function fieldLabel(field: string) {
  return field
    .split('_')
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ')
}

function changeValue(field: string, value: ChangeValue) {
  if (value === null) return '—'
  if (MONEY_FIELDS.has(field)) return formatMoney(String(value))
  return String(value)
}

export function ChangeHistoryRow({ lineId, lineItemName }: ChangeHistoryRowProps) {
  const [page, setPage] = useState(1)
  const query = useQuery({
    queryKey: ['invoice-line-history', lineId, page],
    queryFn: () => billingApi.getInvoiceLineHistory(lineId, page),
  })

  return (
    <tr className="history-row">
      <td colSpan={6}>
        <section
          className="history-panel"
          id={`invoice-line-history-${lineId}`}
          aria-label={`Change history for ${lineItemName}`}
        >
          <div className="history-header">
            <div>
              <p className="eyebrow">Audit trail</p>
              <h3>Change history</h3>
            </div>
            {query.data && (
              <span className="result-count">
                {query.data.count.toLocaleString()} {query.data.count === 1 ? 'change' : 'changes'}
              </span>
            )}
          </div>

          {query.isPending ? (
            <p className="history-state" role="status">Loading change history…</p>
          ) : query.isError ? (
            <div className="history-state history-error" role="alert">
              <span>Change history could not be loaded.</span>
              <button className="text-button" type="button" onClick={() => query.refetch()}>
                Try again
              </button>
            </div>
          ) : query.data.results.length === 0 ? (
            <p className="history-state">No changes recorded yet.</p>
          ) : (
            <ol className="history-list">
              {query.data.results.map((entry) => (
                <li key={entry.id}>
                  <time dateTime={entry.created_at}>{formatDateTime(entry.created_at)}</time>
                  <div className="history-changes">
                    {Object.entries(entry.changes).map(([field, values]) => (
                      <div className="history-change" key={field}>
                        <span className="history-field">{fieldLabel(field)}</span>
                        <span className="history-values">
                          <span>{changeValue(field, values.old)}</span>
                          <span aria-hidden="true">→</span>
                          <span>{changeValue(field, values.new)}</span>
                        </span>
                      </div>
                    ))}
                  </div>
                </li>
              ))}
            </ol>
          )}
          {query.data && (
            <Pagination
              currentPage={page}
              count={query.data.count}
              onPageChange={setPage}
            />
          )}
        </section>
      </td>
    </tr>
  )
}
