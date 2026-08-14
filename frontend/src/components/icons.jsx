// Minimal stroke-based icon set matching Logo.jsx's line weight and
// currentColor pattern — kept to simple geometric primitives (circles,
// short paths) rather than dense multi-point illustrations, consistent with
// Design.md's flat/quiet aesthetic.

const base = {
  viewBox: '0 0 20 20',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 1.6,
  strokeLinecap: 'round',
  strokeLinejoin: 'round',
  'aria-hidden': 'true',
}

export function LayersIcon({ className = 'h-4 w-4' }) {
  return (
    <svg {...base} className={className}>
      <path d="M10 3.5 16 7l-6 3.5L4 7l6-3.5Z" />
      <path d="M4 10.5 10 14l6-3.5" />
      <path d="M4 13.5 10 17l6-3.5" />
    </svg>
  )
}

export function PulseIcon({ className = 'h-4 w-4' }) {
  return (
    <svg {...base} className={className}>
      <path d="M2.5 10h3.5l1.8-5 3.4 9 1.8-4h4.5" />
    </svg>
  )
}

export function ShieldCheckIcon({ className = 'h-4 w-4' }) {
  return (
    <svg {...base} className={className}>
      <path d="M10 2.5 16 5v4.5c0 4-2.6 6.8-6 8-3.4-1.2-6-4-6-8V5l6-2.5Z" />
      <path d="M7.2 10 9.3 12.1 13 7.8" />
    </svg>
  )
}

export function OverlapCirclesIcon({ className = 'h-4 w-4' }) {
  return (
    <svg {...base} className={className}>
      <circle cx="7.5" cy="10" r="4.5" />
      <circle cx="12.5" cy="10" r="4.5" />
    </svg>
  )
}

export function TrendUpIcon({ className = 'h-4 w-4' }) {
  return (
    <svg {...base} className={className}>
      <path d="M3 14.5 8 9.5 11 12.5 17 6.5" />
      <path d="M12.5 6.5H17V11" />
    </svg>
  )
}

export function FolderIcon({ className = 'h-4 w-4' }) {
  return (
    <svg {...base} className={className}>
      <path d="M3 6.2c0-.66.54-1.2 1.2-1.2h3.4l1.4 1.8H15.8c.66 0 1.2.54 1.2 1.2v6.8c0 .66-.54 1.2-1.2 1.2H4.2c-.66 0-1.2-.54-1.2-1.2V6.2Z" />
    </svg>
  )
}

export function BarsIcon({ className = 'h-4 w-4' }) {
  return (
    <svg {...base} className={className}>
      <path d="M4.5 16V9" />
      <path d="M10 16V4" />
      <path d="M15.5 16V11.5" />
    </svg>
  )
}

export function ChatIcon({ className = 'h-4 w-4' }) {
  return (
    <svg {...base} className={className}>
      <path d="M3.5 5.2c0-.66.54-1.2 1.2-1.2h10.6c.66 0 1.2.54 1.2 1.2v7.1c0 .66-.54 1.2-1.2 1.2H9l-3.8 2.6v-2.6H4.7c-.66 0-1.2-.54-1.2-1.2V5.2Z" />
    </svg>
  )
}

export const DIMENSION_ICONS = {
  technicalDepth: LayersIcon,
  engineeringActivity: PulseIcon,
  codeQuality: ShieldCheckIcon,
  collaboration: OverlapCirclesIcon,
  projectImpact: TrendUpIcon,
}
