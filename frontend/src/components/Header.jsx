import { useState } from 'react'

export default function Header({ onAnalyze, loading }) {
  const [value, setValue] = useState('')

  function handleSubmit(event) {
    event.preventDefault()
    const trimmed = value.trim()
    if (trimmed) onAnalyze(trimmed)
  }

  return (
    <header className="border-b border-hairline bg-surface">
      <div className="mx-auto max-w-4xl px-6 py-5">
        <h1 className="text-lg font-medium">DevLens</h1>
        <form onSubmit={handleSubmit} className="mt-3 flex gap-2">
          <input
            type="text"
            value={value}
            onChange={(event) => setValue(event.target.value)}
            placeholder="GitHub username"
            className="flex-1 rounded-md border border-hairline bg-page px-3 py-2 text-sm text-ink placeholder:text-ink-muted focus:outline-none focus:ring-1 focus:ring-accent"
          />
          <button
            type="submit"
            disabled={loading || !value.trim()}
            className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-white disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? 'Analyzing…' : 'Analyze'}
          </button>
        </form>
      </div>
    </header>
  )
}
