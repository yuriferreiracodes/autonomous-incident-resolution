import type { ReactNode } from 'react'
import type { Incident } from '../api'
import { fullTime, timeAgo, type Tone } from '../incidents'

interface Event {
  title: string
  tone: Tone
  detail?: ReactNode
  time?: string
}

/** The API saves only two times: first and last seen. The other events have no time. */
function eventsOf(incident: Incident): Event[] {
  const { status, analysis } = incident
  const events: Event[] = [
    {
      title: incident.source === 'app' ? 'Exception caught' : 'Alert received',
      tone: 'critical',
      time: incident.first_seen,
    },
  ]
  if (incident.occurrences > 1) {
    events.push({
      title: `Seen ${incident.occurrences} times`,
      tone: 'neutral',
      detail: 'Last time',
      time: incident.last_seen,
    })
  }
  if (analysis) {
    events.push({
      title: 'Root cause found',
      tone: 'accent',
      detail: `By ${incident.analyzed_by}`,
    })
  }
  if (status === 'analyzing') events.push({ title: 'Agent is reading the evidence', tone: 'accent' })
  if (status === 'awaiting_approval') events.push({ title: 'Waiting for approval', tone: 'warning' })
  if (status === 'creating_issue') events.push({ title: 'Creating the issue', tone: 'accent' })
  if (status === 'rejected') events.push({ title: 'Rejected by a human', tone: 'neutral' })
  if (status === 'failed') events.push({ title: 'Agent run failed', tone: 'critical' })
  if (status === 'approved' || incident.issue_url) {
    events.push({
      title: 'Approved by a human',
      tone: 'success',
      detail: incident.issue_url ? (
        <a href={incident.issue_url} target="_blank" rel="noopener">
          Open the GitHub issue
        </a>
      ) : (
        'Dry run, no issue created'
      ),
    })
  }
  if (status === 'resolved') events.push({ title: 'Resolved', tone: 'success' })
  return events
}

export default function Timeline({ incident }: { incident: Incident }) {
  return (
    <ol className="timeline">
      {eventsOf(incident).map(({ title, tone, detail, time }) => (
        <li key={title}>
          <span className={`dot tone-${tone}`} />
          <strong>{title}</strong>
          {(detail || time) && (
            <span className="muted">
              {detail}
              {detail && time && ' '}
              {time && (
                <time dateTime={time} title={fullTime(time)}>
                  {timeAgo(time)}
                </time>
              )}
            </span>
          )}
        </li>
      ))}
    </ol>
  )
}
