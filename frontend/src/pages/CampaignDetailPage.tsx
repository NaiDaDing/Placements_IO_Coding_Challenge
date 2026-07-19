import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { billingApi } from '../api/billing'
import { ErrorState, LoadingState } from '../components/AsyncState'
import { Money } from '../components/Money'
import { PageHeader } from '../components/PageHeader'
import { VarianceBadge } from '../components/VarianceBadge'
import { formatDate } from '../utils/format'

export function CampaignDetailPage() {
  const id = Number(useParams().id)
  const query = useQuery({
    queryKey: ['campaign', id],
    queryFn: () => billingApi.getCampaign(id),
    enabled: Number.isInteger(id) && id > 0,
  })

  if (query.isPending) return <LoadingState label="Loading campaign" />
  if (query.isError || !query.data) return <ErrorState onRetry={() => query.refetch()} />

  const campaign = query.data

  return (
    <div className="page">
      <PageHeader
        eyebrow={`Campaign #${campaign.id}`}
        title={campaign.name}
        description="Campaign overview and related billing records."
        breadcrumbs={[{ label: 'Campaigns', to: '/campaigns' }, { label: campaign.name }]}
      />

      <section className="summary-grid" aria-label="Campaign totals">
        <article className="summary-card">
          <p>Booked amount</p>
          <Money value={campaign.total_booked_amount} emphasis="strong" />
          <small>Contracted across {campaign.line_item_count.toLocaleString()} line items</small>
        </article>
        <article className="summary-card">
          <p>Actual amount</p>
          <Money value={campaign.total_actual_amount} emphasis="strong" />
          <small>Delivered media</small>
        </article>
        <article className="summary-card">
          <p>Variance</p>
          <VarianceBadge booked={campaign.total_booked_amount} actual={campaign.total_actual_amount} />
          <small>Actual delivery vs booked</small>
        </article>
      </section>

      <section className="detail-grid">
        <article className="surface detail-card">
          <div>
            <p className="field-label">Campaign ID</p>
            <p className="field-value">#{campaign.id}</p>
          </div>
          <div>
            <p className="field-label">Line items</p>
            <p className="field-value">{campaign.line_item_count.toLocaleString()}</p>
          </div>
          <div>
            <p className="field-label">Created</p>
            <p className="field-value">{formatDate(campaign.created_at)}</p>
          </div>
          <div>
            <p className="field-label">Last updated</p>
            <p className="field-value">{formatDate(campaign.updated_at)}</p>
          </div>
        </article>

        <aside className="surface related-card">
          <p className="eyebrow">Related records</p>
          <h2>Continue reviewing</h2>
          <p>See the booked line items or invoices associated with this campaign.</p>
          <div className="button-group">
            <Link className="primary-button" to={`/line-items?campaign=${campaign.id}`}>Line items</Link>
            <Link className="secondary-button" to={`/invoices?campaign=${campaign.id}`}>Invoices</Link>
          </div>
        </aside>
      </section>
    </div>
  )
}
