interface PaginationProps {
  currentPage: number
  count: number
  pageSize?: number
  onPageChange: (page: number) => void
}

export function Pagination({
  currentPage,
  count,
  pageSize = 25,
  onPageChange,
}: PaginationProps) {
  const totalPages = Math.max(1, Math.ceil(count / pageSize))

  if (count <= pageSize) {
    return null
  }

  return (
    <nav className="pagination" aria-label="Pagination">
      <button
        className="secondary-button"
        type="button"
        disabled={currentPage <= 1}
        onClick={() => onPageChange(currentPage - 1)}
      >
        Previous
      </button>
      <span>
        Page <strong>{currentPage}</strong> of {totalPages}
      </span>
      <button
        className="secondary-button"
        type="button"
        disabled={currentPage >= totalPages}
        onClick={() => onPageChange(currentPage + 1)}
      >
        Next
      </button>
    </nav>
  )
}
