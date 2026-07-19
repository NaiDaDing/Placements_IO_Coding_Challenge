import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { billingApi } from '../api/billing'
import { EmptyState, ErrorState, LoadingState } from '../components/AsyncState'
import { Money } from '../components/Money'
import { PageHeader } from '../components/PageHeader'
import { Pagination } from '../components/Pagination'
import { SearchField } from '../components/SearchField'
import { VarianceBadge } from '../components/VarianceBadge'
import { useListControls } from '../hooks/useListControls'

export function CampaignsPage() {
  const { page, search, setPage, setSearch } = useListControls()
  const query = useQuery({
    queryKey: ['campaigns', { page, search }],
    queryFn: () => billingApi.getCampaigns({ page, search, ordering: 'name' }),
  })

  return (
    <div className="page">
      <PageHeader
        eyebrow=""
        title="Campaigns"
        description="Review advertiser campaigns and move into their billing records."
      />

      <section className="surface" aria-label="Campaign list">
        <div className="surface-toolbar">
          <SearchField
            value={search}
            placeholder="Search campaigns"
            onSearch={setSearch}
          />
          {query.data && <span className="result-count">{query.data.count.toLocaleString()} campaigns</span>}
        </div>

        {query.isPending ? (
          <LoadingState label="Loading campaigns" />
        ) : query.isError ? (
          <ErrorState onRetry={() => query.refetch()} />
        ) : query.data.results.length === 0 ? (
          <EmptyState title="No campaigns found" />
        ) : (
          <>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Campaign</th>
                    <th scope="col" className="numeric-cell">Line items</th>
                    <th scope="col" className="numeric-cell">Booked</th>
                    <th scope="col" className="numeric-cell">Actual</th>
                    <th scope="col" className="numeric-cell">Variance</th>
                    <th scope="col"><span className="sr-only">Open</span></th>
                  </tr>
                </thead>
                <tbody>
                  {query.data.results.map((campaign) => (
                    <tr key={campaign.id}>
                      <td>
                        <Link className="primary-link" to={`/campaigns/${campaign.id}`}>{campaign.name}</Link>
                        <span className="cell-note">#{campaign.id}</span>
                      </td>
                      <td className="numeric-cell muted-cell">{campaign.line_item_count.toLocaleString()}</td>
                      <td className="numeric-cell"><Money value={campaign.total_booked_amount} /></td>
                      <td className="numeric-cell"><Money value={campaign.total_actual_amount} /></td>
                      <td className="numeric-cell">
                        <VarianceBadge booked={campaign.total_booked_amount} actual={campaign.total_actual_amount} />
                      </td>
                      <td className="row-action"><Link to={`/campaigns/${campaign.id}`} aria-label={`Open ${campaign.name}`}>View</Link></td>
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
