import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { billingApi } from '../api/billing'
import { ErrorState, LoadingState } from '../components/AsyncState'
import { Money } from '../components/Money'
import { PageHeader } from '../components/PageHeader'
import { formatDate } from '../utils/format'

export function LineItemDetailPage() {
  const id = Number(useParams().id)
  const query = useQuery({
    queryKey: ['line-item', id],
    queryFn: () => billingApi.getLineItem(id),
    enabled: Number.isInteger(id) && id > 0,
  })

  if (query.isPending) return <LoadingState label="Loading line item" />
  if (query.isError || !query.data) return <ErrorState onRetry={() => query.refetch()} />

  const lineItem = query.data

  return (
    <div className="page">
      <PageHeader
        eyebrow={`Line item #${lineItem.id}`}
        title={lineItem.name}
        description="Contracted delivery and campaign context."
        breadcrumbs={[{ label: 'Line items', to: '/line-items' }, { label: lineItem.name }]}
        action={<Link className="secondary-button" to={`/campaigns/${lineItem.campaign}`}>View campaign</Link>}
      />

      <section className="surface detail-card detail-card-wide">
        <div className="amount-feature">
          <p className="field-label">Booked amount</p>
          <Money value={lineItem.booked_amount} emphasis="strong" />
        </div>
        <div>
          <p className="field-label">Campaign</p>
          <Link className="field-value primary-link" to={`/campaigns/${lineItem.campaign}`}>{lineItem.campaign_name}</Link>
        </div>
        <div>
          <p className="field-label">Last updated</p>
          <p className="field-value">{formatDate(lineItem.updated_at)}</p>
        </div>
      </section>
    </div>
  )
}
