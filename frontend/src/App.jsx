import { useState } from 'react'
import { analyzeUsername } from './api/client'
import Header from './components/Header'
import Dashboard from './pages/Dashboard'

export default function App() {
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function handleAnalyze(username) {
    setLoading(true)
    setError(null)
    try {
      const result = await analyzeUsername(username)
      setReport(result)
    } catch (err) {
      setError(err.detail || err.message || 'Something went wrong')
      setReport(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen">
      <Header onAnalyze={handleAnalyze} loading={loading} />
      <main className="py-2">
        {loading && (
          <p className="mx-auto max-w-4xl px-6 py-10 text-sm text-ink-muted">
            Pulling GitHub data and running the analysis pipeline — this can take up to a minute for a fresh lookup.
          </p>
        )}
        {!loading && error && (
          <p className="mx-auto max-w-4xl px-6 py-10 text-sm text-critical">{error}</p>
        )}
        {!loading && !error && !report && (
          <p className="mx-auto max-w-4xl px-6 py-10 text-sm text-ink-muted">
            Enter a public GitHub username above to generate a report.
          </p>
        )}
        {!loading && !error && report && <Dashboard report={report} />}
      </main>
    </div>
  )
}
