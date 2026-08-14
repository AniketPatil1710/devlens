function SparkleIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
      <path d="M8 0c.3 2.7 1 4.7 2.1 5.9C11.3 7 13.3 7.7 16 8c-2.7.3-4.7 1-5.9 2.1C8.9 11.3 8.2 13.3 8 16c-.3-2.7-1-4.7-2.1-5.9C4.7 9 2.7 8.3 0 8c2.7-.3 4.7-1 5.9-2.1C7 4.7 7.7 2.7 8 0Z" />
    </svg>
  )
}

export default function Summary({ explanation }) {
  return (
    <section className="border-t border-hairline py-6">
      <div className="rounded-md bg-accent/8 p-4">
        <div className="flex items-center gap-1.5 text-sm font-medium text-accent">
          <SparkleIcon />
          Summary
        </div>
        {explanation.available ? (
          <p className="mt-2 text-sm leading-relaxed text-ink">{explanation.text}</p>
        ) : (
          <p className="mt-2 text-sm text-ink-muted">Summary unavailable right now — the scores and evidence above are unaffected.</p>
        )}
        {explanation.available && explanation.hadUnverifiedClaims && (
          <p className="mt-2 text-xs text-ink-muted">
            Some statements were removed because they couldn't be verified against the underlying data.
          </p>
        )}
      </div>
    </section>
  )
}
