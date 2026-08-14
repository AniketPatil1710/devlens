import Logo from './Logo'

function barColor(pct, isTop) {
  if (pct === 0) return 'bg-muted-fill'
  if (isTop) return 'bg-good'
  return 'bg-accent'
}

export default function RoleMatch({ roleMatches }) {
  const topPct = Math.max(...roleMatches.map((m) => m.matchPercent), 0)

  return (
    <section className="rounded-md border border-hairline bg-surface p-5 shadow-sm">
      <h2 className="flex items-center gap-1.5 text-sm font-medium text-ink-secondary">
        <Logo className="h-4 w-4" />
        Role match
      </h2>
      <p className="mt-1 text-xs text-ink-muted">
        Similarity to a curated reference profile per role — not a guarantee of fit.
      </p>
      <div className="mt-4 space-y-3">
        {roleMatches.map((match) => {
          const isTop = match.matchPercent === topPct && match.matchPercent > 0
          return (
            <div key={match.role}>
              <div className="flex items-baseline justify-between text-sm">
                <span className="text-ink">{match.role}</span>
                <span className="tabular-nums text-ink-secondary">{match.matchPercent.toFixed(1)}%</span>
              </div>
              <div className="mt-1 h-2 rounded-full bg-page">
                <div
                  className={`h-2 rounded-full ${barColor(match.matchPercent, isTop)}`}
                  style={{ width: `${Math.max(match.matchPercent, 2)}%` }}
                />
              </div>
            </div>
          )
        })}
      </div>
    </section>
  )
}
