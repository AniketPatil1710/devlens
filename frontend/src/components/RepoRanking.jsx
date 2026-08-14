export default function RepoRanking({ repoRanking }) {
  const top = repoRanking.slice(0, 10)

  return (
    <section className="border-t border-hairline py-6">
      <h2 className="text-sm font-medium text-ink-secondary">Strongest repositories</h2>
      <div className="mt-3 divide-y divide-hairline rounded-md border border-hairline bg-surface shadow-sm">
        {top.map((repo) => (
          <div key={repo.name} className="flex items-center justify-between gap-4 px-4 py-3 transition-colors hover:bg-page/60">
            <div className="min-w-0">
              <div className="flex items-baseline gap-2">
                <span className="truncate text-sm font-medium">{repo.name}</span>
                {repo.primaryLanguage && (
                  <span className="shrink-0 text-xs text-ink-muted">{repo.primaryLanguage}</span>
                )}
              </div>
              <div className="truncate text-xs text-ink-secondary">{repo.reason}</div>
            </div>
            <div className="shrink-0 tabular-nums text-sm text-ink-secondary">{repo.score.toFixed(1)}</div>
          </div>
        ))}
        {top.length === 0 && (
          <div className="px-4 py-6 text-sm text-ink-muted">No repositories to rank yet.</div>
        )}
      </div>
    </section>
  )
}
