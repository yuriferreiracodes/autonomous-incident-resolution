import { useEffect, useRef } from 'react'
import { SearchX, ShieldCheck } from 'lucide-react'
import type { Incident } from '../api'
import { fullTime, groupIncidents, STATUS, timeAgo } from '../incidents'
import { StatusIcon } from './StatusIcon'

interface Props {
  incidents: Incident[] | null
  searching: boolean
  selectedId: number | null
  onSelect: (id: number) => void
}

export default function IncidentList({ incidents, searching, selectedId, onSelect }: Props) {
  const selectedRow = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    selectedRow.current?.scrollIntoView({ block: 'nearest' })
  }, [selectedId])

  if (incidents === null) {
    return (
      <div className="skeletons" role="status" aria-label="Loading incidents">
        {[72, 54, 64, 48].map((width) => (
          <div key={width} className="skeleton" style={{ width: `${width}%` }} />
        ))}
      </div>
    )
  }

  if (incidents.length === 0) {
    const Icon = searching ? SearchX : ShieldCheck
    return (
      <div className="empty">
        <Icon size={20} aria-hidden />
        <p>{searching ? 'No incident matches your search.' : 'No incidents here.'}</p>
        {!searching && <p className="muted">Create a test error from the menu to see the flow.</p>}
      </div>
    )
  }

  return groupIncidents(incidents).map(({ label, items }) => (
    <section key={label} aria-label={label}>
      <h3 className="group-title">
        {label} <span>{items.length}</span>
      </h3>
      {items.map((incident) => {
        const selected = incident.id === selectedId
        return (
          <button
            key={incident.id}
            ref={selected ? selectedRow : undefined}
            className="row"
            aria-current={selected || undefined}
            onClick={() => onSelect(incident.id)}
          >
            <StatusIcon status={incident.status} />
            <span className="row-title">{incident.title}</span>
            <time dateTime={incident.last_seen} title={fullTime(incident.last_seen)}>
              {timeAgo(incident.last_seen)}
            </time>
            <span className="row-meta">
              {STATUS[incident.status].label}
              {incident.occurrences > 1 && ` · ${incident.occurrences} times`}
              {incident.message && ` · ${incident.message}`}
            </span>
          </button>
        )
      })}
    </section>
  ))
}
