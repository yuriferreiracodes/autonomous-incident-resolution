import { ChevronRight } from 'lucide-react'
import type { Incident } from '../api'
import { STAGES } from './Workflow'

/** Shown when no incident is selected: how many incidents wait at each stage. */
export default function Overview({ incidents }: { incidents: Incident[] }) {
  const count = (...statuses: Incident['status'][]) =>
    incidents.filter(({ status }) => statuses.includes(status)).length
  const rows = [
    `${incidents.length} recorded`,
    `${count('open', 'failed', 'rejected')} to analyze, ${count('analyzing')} running`,
    `${count('awaiting_approval')} waiting for you`,
    `${incidents.filter(({ issue_url }) => issue_url).length} created`,
  ]
  const waiting = count('awaiting_approval')

  return (
    <div className="overview">
      <h2>
        {waiting
          ? `${waiting} ${waiting === 1 ? 'incident needs' : 'incidents need'} your approval`
          : 'Nothing needs your approval'}
      </h2>
      <p className="muted">The agent finds the cause. Nothing leaves the app before you approve it.</p>
      <ol>
        {STAGES.map(({ name, actor, icon: Icon }, index) => (
          <li key={name}>
            <Icon size={16} aria-hidden />
            <strong>{name}</strong>
            <span className="muted">{actor}</span>
            <span>{rows[index]}</span>
          </li>
        ))}
      </ol>
      <p className="muted hint">
        <ChevronRight size={14} aria-hidden /> Select an incident, or press <kbd>J</kbd> and{' '}
        <kbd>K</kbd> to move and <kbd>/</kbd> to search.
      </p>
    </div>
  )
}
