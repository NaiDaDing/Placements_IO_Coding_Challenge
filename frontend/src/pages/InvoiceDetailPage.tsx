import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Fragment, useEffect, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { billingApi } from '../api/billing'
import { ApiError } from '../api/client'
import { ErrorState, LoadingState } from '../components/AsyncState'
import { ChangeHistoryRow } from '../components/ChangeHistoryRow'
import { Money } from '../components/Money'
import { PageHeader } from '../components/PageHeader'
import { VarianceBadge } from '../components/VarianceBadge'
import type { InvoiceLine } from '../types/billing'
import { formatDate } from '../utils/format'

const SAVED_LABEL_TIMEOUT_MS = 4000

function adjustmentError(error: Error | null) {
  if (!(error instanceof ApiError) || !error.details || typeof error.details !== 'object') {
    return error?.message ?? 'The adjustment could not be saved.'
  }

  if ('adjustment' in error.details && Array.isArray(error.details.adjustment)) {
    return String(error.details.adjustment[0])
  }

  return error.message
}

export function InvoiceDetailPage() {
  const id = Number(useParams().id)
  const queryClient = useQueryClient()
  const [editingLineId, setEditingLineId] = useState<number | null>(null)
  const [draftAdjustment, setDraftAdjustment] = useState('')
  const [savedLineId, setSavedLineId] = useState<number | null>(null)
  const [historyLineId, setHistoryLineId] = useState<number | null>(null)

  useEffect(() => {
    if (savedLineId === null) return

    const timer = setTimeout(() => setSavedLineId(null), SAVED_LABEL_TIMEOUT_MS)
    return () => clearTimeout(timer)
  }, [savedLineId])

  const query = useQuery({
    queryKey: ['invoice', id],
    queryFn: () => billingApi.getInvoice(id),
    enabled: Number.isInteger(id) && id > 0,
  })

  const mutation = useMutation({
    mutationFn: ({ lineId, adjustment }: { lineId: number; adjustment: string }) =>
      billingApi.updateAdjustment(lineId, adjustment),
    onSuccess: async (_, variables) => {
      setSavedLineId(variables.lineId)
      setEditingLineId(null)
      await queryClient.invalidateQueries({ queryKey: ['invoice', id] })
      await queryClient.invalidateQueries({ queryKey: ['invoices'] })
      await queryClient.invalidateQueries({ queryKey: ['invoice-line-history', variables.lineId] })
    },
  })

  function startEditing(line: InvoiceLine) {
    mutation.reset()
    setSavedLineId(null)
    setEditingLineId(line.id)
    setDraftAdjustment(line.adjustment)
  }

  function cancelEditing() {
    mutation.reset()
    setEditingLineId(null)
  }

  function saveAdjustment(event: FormEvent, lineId: number) {
    event.preventDefault()
    mutation.mutate({ lineId, adjustment: draftAdjustment })
  }

  if (query.isPending) return <LoadingState label="Loading invoice" />
  if (query.isError || !query.data) return <ErrorState onRetry={() => query.refetch()} />

  const invoice = query.data

  return (
    <div className="page invoice-detail-page">
      <PageHeader
        eyebrow="Invoice detail"
        title={invoice.invoice_number}
        description={`Prepared for ${invoice.campaign.name}`}
        breadcrumbs={[{ label: 'Invoices', to: '/invoices' }, { label: invoice.invoice_number }]}
        action={<Link className="secondary-button" to={`/campaigns/${invoice.campaign.id}`}>View campaign</Link>}
      />

      <section className="summary-grid" aria-label="Invoice totals">
        <article className="summary-card">
          <p>Actual amount</p>
          <Money value={invoice.total_actual_amount} emphasis="strong" />
          <small>Delivered media</small>
        </article>
        <article className="summary-card adjustment-summary">
          <p>Adjustments</p>
          <Money value={invoice.total_adjustment} />
          <small>Billing corrections</small>
        </article>
        <article className="summary-card final-summary">
          <p>Final amount</p>
          <Money value={invoice.total_amount} emphasis="strong" />
          <small>Amount to invoice</small>
        </article>
      </section>

      <section className="surface invoice-lines" aria-labelledby="invoice-lines-title">
        <div className="surface-toolbar invoice-lines-header">
          <div>
            <p className="eyebrow">Billing breakdown</p>
            <h2 id="invoice-lines-title">Invoice lines</h2>
          </div>
          <span className="result-count">{invoice.lines.length.toLocaleString()} lines</span>
        </div>

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th scope="col">Line item</th>
                <th scope="col" className="numeric-cell">Booked</th>
                <th scope="col" className="numeric-cell">Actual</th>
                <th scope="col" className="numeric-cell">Adjustment</th>
                <th scope="col" className="numeric-cell">Final</th>
                <th scope="col"><span className="sr-only">Edit adjustment</span></th>
              </tr>
            </thead>
            <tbody>
              {invoice.lines.map((line) => {
                const isEditing = editingLineId === line.id
                const isSaving = isEditing && mutation.isPending
                const wasSaved = savedLineId === line.id && !isEditing

                const isHistoryOpen = historyLineId === line.id

                return (
                  <Fragment key={line.id}>
                  <tr className={isEditing ? 'editing-row' : undefined}>
                    <td>
                      <Link className="primary-link" to={`/line-items/${line.line_item.id}`}>{line.line_item.name}</Link>
                      <span className="cell-note">Line #{line.line_item.id}</span>
                    </td>
                    <td className="numeric-cell"><Money value={line.line_item.booked_amount} /></td>
                    <td className="numeric-cell">
                      <Money value={line.actual_amount} />
                      <VarianceBadge booked={line.line_item.booked_amount} actual={line.actual_amount} />
                    </td>
                    <td className="numeric-cell adjustment-cell">
                      {isEditing ? (
                        <form className="adjustment-form" onSubmit={(event) => saveAdjustment(event, line.id)}>
                          <label className="sr-only" htmlFor={`adjustment-${line.id}`}>Adjustment for {line.line_item.name}</label>
                          <div className="money-input">
                            <span aria-hidden="true">$</span>
                            <input
                              id={`adjustment-${line.id}`}
                              type="text"
                              inputMode="decimal"
                              pattern="-?\d+(\.\d{1,2})?"
                              title="Dollar amount with up to two decimals, e.g. -125.50"
                              required
                              autoFocus
                              value={draftAdjustment}
                              disabled={isSaving}
                              onChange={(event) => setDraftAdjustment(event.target.value)}
                            />
                          </div>
                          <div className="inline-actions">
                            <button className="primary-button compact-button" type="submit" disabled={isSaving}>
                              {isSaving ? 'Saving…' : 'Save'}
                            </button>
                            <button className="text-button compact-button" type="button" disabled={isSaving} onClick={cancelEditing}>Cancel</button>
                          </div>
                          {mutation.isError && <span className="inline-error" role="alert">{adjustmentError(mutation.error)}</span>}
                        </form>
                      ) : (
                        <>
                          <Money value={line.adjustment} />
                          {wasSaved && <span className="saved-label" role="status">Saved</span>}
                        </>
                      )}
                    </td>
                    <td className="numeric-cell final-cell"><Money value={line.final_amount} emphasis="strong" /></td>
                    <td className="row-action">
                      <div className="row-actions">
                        {!isEditing && (
                          <button className="text-button" type="button" onClick={() => startEditing(line)}>
                            Edit
                          </button>
                        )}
                        <button
                          className="text-button"
                          type="button"
                          aria-expanded={isHistoryOpen}
                          aria-controls={`invoice-line-history-${line.id}`}
                          onClick={() => setHistoryLineId(isHistoryOpen ? null : line.id)}
                        >
                          History
                        </button>
                      </div>
                    </td>
                  </tr>
                  {isHistoryOpen && (
                    <ChangeHistoryRow lineId={line.id} lineItemName={line.line_item.name} />
                  )}
                  </Fragment>
                )
              })}
            </tbody>
            <tfoot>
              <tr>
                <th scope="row">Invoice total</th>
                <td />
                <td className="numeric-cell"><Money value={invoice.total_actual_amount} emphasis="strong" /></td>
                <td className="numeric-cell"><Money value={invoice.total_adjustment} /></td>
                <td className="numeric-cell"><Money value={invoice.total_amount} emphasis="strong" /></td>
                <td />
              </tr>
            </tfoot>
          </table>
        </div>

        <footer className="invoice-meta">
          <span>Created {formatDate(invoice.created_at)}</span>
          <span>Updated {formatDate(invoice.updated_at)}</span>
        </footer>
      </section>
    </div>
  )
}
