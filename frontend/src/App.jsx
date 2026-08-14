import { useState } from 'react'
import { analyzeUsername } from './api/client'
import Header from './components/Header'
import Logo from './components/Logo'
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
      <main>
        {loading && (
          <div className="mx-auto flex max-w-4xl flex-col items-center gap-3 px-6 py-24 text-center">
            <Logo className="h-10 w-10 animate-pulse text-accent" />
            <p className="text-sm text-ink-secondary">
              Pulling GitHub data and running the analysis pipeline…
            </p>
            <p className="text-xs text-ink-muted">A fresh lookup can take up to a minute.</p>
          </div>
        )}
        {!loading && error && (
          <div className="mx-auto max-w-4xl px-6 py-24 text-center">
            <p className="text-sm text-critical">{error}</p>
          </div>
        )}
        {!loading && !error && !report && (
          <div className="mx-auto flex max-w-4xl flex-col items-center gap-3 px-6 py-24 text-center">
            <Logo className="h-12 w-12 text-accent" />
            <h2 className="text-xl font-medium text-ink">Evidence-based developer analysis</h2>
            <p className="max-w-sm text-sm text-ink-secondary">
              Enter a public GitHub username above — every number in the report traces back to
              something the pipeline actually pulled and computed, cited alongside it.
            </p>
          </div>
        )}
        {!loading && !error && report && <Dashboard report={report} />}
      </main>
    </div>
  )
}
