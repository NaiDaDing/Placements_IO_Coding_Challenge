interface ErrorStateProps {
  message?: string
  onRetry?: () => void
}

export function LoadingState({ label = 'Loading' }: { label?: string }) {
  return (
    <div className="state-panel" role="status" aria-live="polite">
      <span className="spinner" aria-hidden="true" />
      <div>
        <strong>{label}</strong>
        <p>Just a moment while the latest billing data is retrieved.</p>
      </div>
    </div>
  )
}

export function ErrorState({
  message = 'The billing data could not be loaded.',
  onRetry,
}: ErrorStateProps) {
  return (
    <div className="state-panel error-panel" role="alert">
      <span className="state-symbol" aria-hidden="true">!</span>
      <div>
        <strong>Something went wrong</strong>
        <p>{message}</p>
        {onRetry && (
          <button className="text-button" type="button" onClick={onRetry}>
            Try again
          </button>
        )}
      </div>
    </div>
  )
}

export function EmptyState({
  title = 'No results',
  message = 'Try changing the search or filters.',
}: {
  title?: string
  message?: string
}) {
  return (
    <div className="empty-state">
      <span className="state-symbol" aria-hidden="true">—</span>
      <strong>{title}</strong>
      <p>{message}</p>
    </div>
  )
}
