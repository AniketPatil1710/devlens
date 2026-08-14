import { DIMENSION_ICONS } from './icons'

const LABELS = {
  technicalDepth: 'Technical depth',
  engineeringActivity: 'Engineering activity',
  codeQuality: 'Code quality',
  collaboration: 'Collaboration',
  projectImpact: 'Project impact',
}

// Design.md: no color-coding by good/bad at the dimension level — every
// bar uses the one accent, fill on a lighter step of the same ramp.
function ScoreCard({ dimension, score, note }) {
  const pct = Math.max(0, Math.min(100, score))
  const Icon = DIMENSION_ICONS[dimension]
  return (
    <div className="rounded-md border border-hairline bg-surface p-4 shadow-sm transition-shadow hover:shadow">
      <div className="flex items-center gap-1.5 text-xs font-medium text-ink-muted">
        {Icon && <Icon className="h-3.5 w-3.5" />}
        {LABELS[dimension] || dimension}
      </div>
      <div className="mt-1.5 text-2xl font-medium tabular-nums">{score.toFixed(1)}</div>
      <div className="mt-3 h-1.5 rounded-full bg-accent-track">
        <div
          className="h-1.5 rounded-full bg-accent"
          style={{ width: `${pct}%` }}
        />
      </div>
      {note && <div className="mt-2 text-xs text-ink-muted">{note}</div>}
    </div>
  )
}

export default function ScoreCards({ dimensionScores }) {
  const dimensions = Object.keys(LABELS).filter((key) => dimensionScores[key])

  return (
    <section>
      <h2 className="text-sm font-medium text-ink-secondary">Dimension scores</h2>
      <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        {dimensions.map((dimension) => (
          <ScoreCard
            key={dimension}
            dimension={dimension}
            score={dimensionScores[dimension].score}
            note={dimensionScores[dimension].note}
          />
        ))}
      </div>
    </section>
  )
}
