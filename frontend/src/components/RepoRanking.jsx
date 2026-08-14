import { FolderIcon } from './icons'

export default function RepoRanking({ repoRanking }) {
  const top = repoRanking.slice(0, 10)

  return (
    <section className="rounded-md border border-hairline bg-surface p-5 shadow-sm">
      <h2 className="flex items-center gap-1.5 text-sm font-medium text-ink-secondary">
        <FolderIcon className="h-4 w-4" />
        Strongest repositories
      </h2>
      <div className="mt-3 divide-y divide-hairline">
        {top.map((repo, index) => (
          <div
            key={repo.name}
            className="-mx-2 flex items-center gap-3 rounded-md px-2 py-3 transition-colors hover:bg-page/60"
          >
            <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-page text-xs font-medium tabular-nums text-ink-muted">
              {index + 1}
            </span>
            <div className="min-w-0 flex-1">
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
          <div className="py-6 text-sm text-ink-muted">No repositories to rank yet.</div>
        )}
      </div>
    </section>
  )
}
