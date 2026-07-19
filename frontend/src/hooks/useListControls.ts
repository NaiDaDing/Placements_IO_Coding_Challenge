import { useSearchParams } from 'react-router-dom'

export function useListControls() {
  const [searchParams, setSearchParams] = useSearchParams()
  const page = Math.max(1, Number(searchParams.get('page')) || 1)
  const search = searchParams.get('search') ?? ''
  const campaign = Number(searchParams.get('campaign')) || undefined

  function updateParam(key: string, value?: string | number) {
    const next = new URLSearchParams(searchParams)

    if (value === undefined || value === '') {
      next.delete(key)
    } else {
      next.set(key, String(value))
    }

    if (key !== 'page') {
      next.delete('page')
    }

    setSearchParams(next)
  }

  return {
    page,
    search,
    campaign,
    setPage: (nextPage: number) => updateParam('page', nextPage),
    setSearch: (nextSearch: string) => updateParam('search', nextSearch),
  }
}
