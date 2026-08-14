import { useState } from 'react'

function initials(login) {
  return (login || '?').slice(0, 2).toUpperCase()
}

function joinYear(createdAt) {
  if (!createdAt) return null
  return new Date(createdAt).getFullYear()
}

export default function IdentityStrip({ profile }) {
  const year = joinYear(profile.createdAt)
  const [imageFailed, setImageFailed] = useState(false)

  const showImage = profile.avatarUrl && !imageFailed

  return (
    <section className="flex items-center gap-4 rounded-md border border-hairline bg-surface p-5 shadow-sm">
      {showImage ? (
        <img
          src={profile.avatarUrl}
          alt=""
          className="h-16 w-16 rounded-full border border-hairline bg-accent-track object-cover"
          onError={() => setImageFailed(true)}
        />
      ) : (
        <div className="flex h-16 w-16 items-center justify-center rounded-full bg-accent-track text-base font-medium text-accent">
          {initials(profile.login)}
        </div>
      )}
      <div>
        <div className="text-lg font-medium">{profile.name || profile.login}</div>
        <div className="text-sm text-ink-secondary">
          @{profile.login}
          {profile.publicRepoCount != null && (
            <span> · {profile.publicRepoCount} public repos</span>
          )}
          {year && <span> · joined {year}</span>}
        </div>
      </div>
    </section>
  )
}
