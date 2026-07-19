import { formatPercent, variancePercent } from '../utils/format'

const NEUTRAL_THRESHOLD = 5

interface VarianceBadgeProps {
  booked: string | number
  actual: string | number
}

export function VarianceBadge({ booked, actual }: VarianceBadgeProps) {
  const variance = variancePercent(booked, actual)

  if (variance === null) {
    if (Number(actual) > 0) {
      return (
        <span className="variance-badge variance-over" title="Delivered with no booked amount">
          Unbooked
        </span>
      )
    }

    return <span className="variance-badge variance-neutral">—</span>
  }

  const tone =
    Math.abs(variance) <= NEUTRAL_THRESHOLD
      ? 'variance-neutral'
      : variance > 0
        ? 'variance-over'
        : 'variance-under'

  return (
    <span className={`variance-badge ${tone}`} title="Actual delivery vs booked amount">
      {formatPercent(variance)}
    </span>
  )
}
