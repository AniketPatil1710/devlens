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
    <section className="flex items-center gap-4 border-b border-hairline py-6">
      {showImage ? (
        <img
          src={profile.avatarUrl}
          alt=""
          className="h-14 w-14 rounded-full border border-hairline bg-accent-track object-cover"
          onError={() => setImageFailed(true)}
        />
      ) : (
        <div className="flex h-14 w-14 items-center justify-center rounded-full bg-accent-track text-sm font-medium text-accent">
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
