import { useState } from 'react'
import { askQuestion } from '../api/client'
import { ChatIcon } from './icons'

export default function AskFollowUp({ username }) {
  const [question, setQuestion] = useState('')
  const [exchanges, setExchanges] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(event) {
    event.preventDefault()
    const trimmed = question.trim()
    if (!trimmed || loading) return

    setLoading(true)
    setError(null)
    try {
      const result = await askQuestion(username, trimmed)
      setExchanges((prev) => [...prev, { question: trimmed, result }])
      setQuestion('')
    } catch (err) {
      setError(err.detail || err.message || 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="rounded-md border border-hairline bg-surface p-5 shadow-sm">
      <h2 className="flex items-center gap-1.5 text-sm font-medium text-ink-secondary">
        <ChatIcon className="h-4 w-4" />
        Ask about this report
      </h2>
      <p className="mt-1 text-xs text-ink-muted">
        Answers are grounded only in the scores and evidence above — not general knowledge.
      </p>

      {exchanges.length > 0 && (
        <div className="mt-4 space-y-4">
          {exchanges.map((exchange, index) => (
            <div key={index}>
              <div className="text-sm font-medium text-ink">{exchange.question}</div>
              {exchange.result.available ? (
                <p className="mt-1 text-sm leading-relaxed text-ink-secondary">{exchange.result.answer}</p>
              ) : (
                <p className="mt-1 text-sm text-ink-muted">
                  {exchange.result.note || 'Unable to answer that right now.'}
                </p>
              )}
            </div>
          ))}
        </div>
      )}

      <form onSubmit={handleSubmit} className="mt-4 flex gap-2">
        <input
          type="text"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="e.g. Which of their repos has the most tests?"
          className="flex-1 rounded-md border border-hairline bg-page px-3 py-2 text-sm text-ink placeholder:text-ink-muted focus:outline-none focus:ring-1 focus:ring-accent"
        />
        <button
          type="submit"
          disabled={loading || !question.trim()}
          className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-white disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading ? 'Asking…' : 'Ask'}
        </button>
      </form>
      {error && <p className="mt-2 text-xs text-critical">{error}</p>}
    </section>
  )
}
