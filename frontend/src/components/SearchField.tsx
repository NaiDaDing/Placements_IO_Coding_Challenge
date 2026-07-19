import { useEffect, useState, type FormEvent } from 'react'

interface SearchFieldProps {
  value: string
  placeholder: string
  onSearch: (value: string) => void
}

export function SearchField({ value, placeholder, onSearch }: SearchFieldProps) {
  const [draft, setDraft] = useState(value)

  useEffect(() => setDraft(value), [value])

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    onSearch(draft.trim())
  }

  return (
    <form className="search-field" role="search" onSubmit={handleSubmit}>
      <label className="sr-only" htmlFor="billing-search">Search</label>
      <input
        id="billing-search"
        type="search"
        value={draft}
        placeholder={placeholder}
        onChange={(event) => setDraft(event.target.value)}
      />
      <button className="secondary-button" type="submit">Search</button>
    </form>
  )
}
