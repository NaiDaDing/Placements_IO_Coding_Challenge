import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { billingApi } from '../api/billing'
import { EmptyState, ErrorState, LoadingState } from '../components/AsyncState'
import { Money } from '../components/Money'
import { PageHeader } from '../components/PageHeader'
import { Pagination } from '../components/Pagination'
import { SearchField } from '../components/SearchField'
import { useListControls } from '../hooks/useListControls'
import { formatDate } from '../utils/format'

export function InvoicesPage() {
  const { page, search, campaign, setPage, setSearch } = useListControls()
  const query = useQuery({
    queryKey: ['invoices', { page, search, campaign }],
    queryFn: () => billingApi.getInvoices({ page, search, campaign, ordering: '-id' }),
  })

  return (
    <div className="page">
      <PageHeader
        eyebrow=""
        title="Invoices"
        description={campaign ? `Showing invoices for campaign #${campaign}.` : 'Review billed totals and make line-level adjustments.'}
      />

      <section className="surface" aria-label="Invoice list">
        <div className="surface-toolbar">
          <SearchField value={search} placeholder="Search invoice or campaign" onSearch={setSearch} />
          {query.data && <span className="result-count">{query.data.count.toLocaleString()} invoices</span>}
        </div>

        {query.isPending ? (
          <LoadingState label="Loading invoices" />
        ) : query.isError ? (
          <ErrorState onRetry={() => query.refetch()} />
        ) : query.data.results.length === 0 ? (
          <EmptyState title="No invoices found" />
        ) : (
          <>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Invoice</th>
                    <th scope="col">Campaign</th>
                    <th scope="col">Updated</th>
                    <th scope="col" className="numeric-cell">Final amount</th>
                    <th scope="col"><span className="sr-only">Open</span></th>
                  </tr>
                </thead>
                <tbody>
                  {query.data.results.map((invoice) => (
                    <tr key={invoice.id}>
                      <td><Link className="primary-link invoice-number" to={`/invoices/${invoice.id}`}>{invoice.invoice_number}</Link></td>
                      <td><Link className="secondary-link" to={`/campaigns/${invoice.campaign.id}`}>{invoice.campaign.name}</Link></td>
                      <td className="muted-cell">{formatDate(invoice.updated_at)}</td>
                      <td className="numeric-cell"><Money value={invoice.total_amount} emphasis="strong" /></td>
                      <td className="row-action"><Link to={`/invoices/${invoice.id}`} aria-label={`Open ${invoice.invoice_number}`}>View</Link></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination currentPage={page} count={query.data.count} onPageChange={setPage} />
          </>
        )}
      </section>
    </div>
  )
}
