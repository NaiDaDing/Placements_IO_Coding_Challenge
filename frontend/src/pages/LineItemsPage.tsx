import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { billingApi } from '../api/billing'
import { EmptyState, ErrorState, LoadingState } from '../components/AsyncState'
import { Money } from '../components/Money'
import { PageHeader } from '../components/PageHeader'
import { Pagination } from '../components/Pagination'
import { SearchField } from '../components/SearchField'
import { useListControls } from '../hooks/useListControls'

export function LineItemsPage() {
  const { page, search, campaign, setPage, setSearch } = useListControls()
  const query = useQuery({
    queryKey: ['line-items', { page, search, campaign }],
    queryFn: () => billingApi.getLineItems({ page, search, campaign, ordering: 'name' }),
  })

  return (
    <div className="page">
      <PageHeader
        eyebrow=""
        title="Line items"
        description={campaign ? `Showing line items for campaign #${campaign}.` : 'Review booked amounts across campaign line items.'}
      />

      <section className="surface" aria-label="Line item list">
        <div className="surface-toolbar">
          <SearchField value={search} placeholder="Search line items" onSearch={setSearch} />
          {query.data && <span className="result-count">{query.data.count.toLocaleString()} line items</span>}
        </div>

        {query.isPending ? (
          <LoadingState label="Loading line items" />
        ) : query.isError ? (
          <ErrorState onRetry={() => query.refetch()} />
        ) : query.data.results.length === 0 ? (
          <EmptyState title="No line items found" />
        ) : (
          <>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Line item</th>
                    <th scope="col">Campaign</th>
                    <th scope="col" className="numeric-cell">Booked amount</th>
                    <th scope="col"><span className="sr-only">Open</span></th>
                  </tr>
                </thead>
                <tbody>
                  {query.data.results.map((lineItem) => (
                    <tr key={lineItem.id}>
                      <td><Link className="primary-link" to={`/line-items/${lineItem.id}`}>{lineItem.name}</Link></td>
                      <td><Link className="secondary-link" to={`/campaigns/${lineItem.campaign}`}>{lineItem.campaign_name}</Link></td>
                      <td className="numeric-cell"><Money value={lineItem.booked_amount} emphasis="strong" /></td>
                      <td className="row-action"><Link to={`/line-items/${lineItem.id}`} aria-label={`Open ${lineItem.name}`}>View</Link></td>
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
