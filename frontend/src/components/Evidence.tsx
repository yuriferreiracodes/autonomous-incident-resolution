import { useState } from 'react'
import type { Incident } from '../api'

type Tab = 'Source' | 'Traceback' | 'Logs' | 'Alert'

export default function Evidence({ evidence }: { evidence: Incident['evidence'] }) {
  const available: Record<Tab, boolean> = {
    Source: Boolean(evidence.source_code),
    Traceback: Boolean(evidence.traceback),
    Logs: evidence.logs.length > 0,
    Alert: Boolean(evidence.alert),
  }
  const tabs = (Object.keys(available) as Tab[]).filter((tab) => available[tab])
  const [tab, setTab] = useState<Tab | undefined>(tabs[0])

  if (!tab) return <p className="muted">No evidence was collected.</p>

  return (
    <div className="evidence">
      <div className="evidence-bar">
        <div role="group" aria-label="Evidence type">
          {tabs.map((name) => (
            <button key={name} aria-pressed={name === tab} onClick={() => setTab(name)}>
              {name}
            </button>
          ))}
        </div>
        {evidence.location && <code>{evidence.location}</code>}
      </div>
      <pre tabIndex={0} aria-label={tab}>
        {tab === 'Source' &&
          evidence.source_code?.split('\n').map((line, index) => (
            // The backend marks the line that failed with ">"
            <span key={index} className={line.startsWith('>') ? 'line failed' : 'line'}>
              {line.slice(1)}
              {'\n'}
            </span>
          ))}
        {tab === 'Traceback' && evidence.traceback}
        {tab === 'Logs' &&
          evidence.logs.map((log, index) => (
            <span key={index} className="line">
              <span className={log.level === 'ERROR' ? 'tone-critical' : 'muted'}>
                {log.level.padEnd(8)}
              </span>
              {log.message}
              {'\n'}
            </span>
          ))}
        {tab === 'Alert' && JSON.stringify(evidence.alert, null, 2)}
      </pre>
    </div>
  )
}
