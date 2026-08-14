export default function Logo({ className = 'h-7 w-7' }) {
  return (
    <svg viewBox="0 0 32 32" fill="none" className={className} aria-hidden="true">
      <circle cx="16" cy="16" r="14" stroke="currentColor" strokeWidth="2.25" />
      <circle cx="16" cy="16" r="7.5" stroke="currentColor" strokeWidth="2.25" />
      <circle cx="16" cy="16" r="2.75" fill="currentColor" />
    </svg>
  )
}
