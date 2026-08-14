import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { BarsIcon } from './icons'

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div className="rounded-md border border-hairline bg-surface px-3 py-2 text-xs shadow-sm">
      <div className="font-medium text-ink">{label}</div>
      <div className="text-ink-secondary">{payload[0].value} commits</div>
    </div>
  )
}

export default function Timeline({ commitFrequencyByMonth }) {
  return (
    <section className="rounded-md border border-hairline bg-surface p-5 shadow-sm">
      <h2 className="flex items-center gap-1.5 text-sm font-medium text-ink-secondary">
        <BarsIcon className="h-4 w-4" />
        Activity over time
      </h2>
      {commitFrequencyByMonth.length === 0 ? (
        <p className="mt-3 text-sm text-ink-muted">No commit history available.</p>
      ) : (
        <div className="mt-3 h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={commitFrequencyByMonth} margin={{ top: 8, right: 8, left: 0, bottom: 0 }} barCategoryGap="24%">
              <CartesianGrid vertical={false} stroke="var(--color-gridline)" strokeDasharray="0" />
              <XAxis
                dataKey="month"
                tick={{ fontSize: 11, fill: 'var(--color-ink-muted)' }}
                axisLine={{ stroke: 'var(--color-gridline)' }}
                tickLine={false}
                interval="preserveStartEnd"
              />
              <YAxis
                tick={{ fontSize: 11, fill: 'var(--color-ink-muted)' }}
                axisLine={false}
                tickLine={false}
                width={28}
                allowDecimals={false}
              />
              <Tooltip content={<CustomTooltip />} cursor={{ fill: 'var(--color-page)' }} />
              <Bar dataKey="commits" fill="var(--color-accent)" radius={[4, 4, 0, 0]} maxBarSize={28} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </section>
  )
}
