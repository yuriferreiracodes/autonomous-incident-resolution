import { useCallback, useEffect, useState } from 'react'
import * as api from './api'
import type { AppConfig, Incident } from './api'
import IncidentDetail from './IncidentDetail'

const REFRESH_MS = 2000
const TEST_ERRORS = [
  { name: 'division', label: 'Division by zero' },
  { name: 'missing-key', label: 'Missing key' },
  { name: 'timeout', label: 'Service timeout' },
]

const messageOf = (error: unknown) => (error instanceof Error ? error.message : String(error))

export default function App() {
  // null means "not loaded yet"
  const [incidents, setIncidents] = useState<Incident[] | null>(null)
  const [config, setConfig] = useState<AppConfig | null>(null)
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState('')
  const [connectionError, setConnectionError] = useState('')

  const refresh = useCallback(async () => {
    try {
      const [newConfig, newIncidents] = await Promise.all([api.getConfig(), api.listIncidents()])
      setConfig(newConfig)
      setIncidents(newIncidents)
      setConnectionError('')
    } catch (error) {
      setConnectionError(`Could not load the incidents: ${messageOf(error)}`)
    }
  }, [])

  useEffect(() => {
    let stopped = false
    let timer: number | undefined

    // Wait for one refresh to finish before planning the next one
    async function poll() {
      await refresh()
      if (!stopped) timer = window.setTimeout(poll, REFRESH_MS)
    }
    void poll()

    return () => {
      stopped = true
      window.clearTimeout(timer)
    }
  }, [refresh])

  async function run(action: () => Promise<unknown>) {
    setBusy(true)
    setActionError('')
    try {
      await action()
    } catch (error) {
      setActionError(messageOf(error))
    }
    await refresh()
    setBusy(false)
  }

  const selected = incidents?.find(({ id }) => id === selectedId)

  return (
    <main>
      <header>
        <h1>Autonomous Incident Resolution</h1>
        {config && (
          <p className="muted">
            Analyzer: {config.analyzer} · GitHub: {config.github_repository ?? 'not connected'}
          </p>
        )}
      </header>

      <section className="actions" aria-label="Create a test error">
        <span>Create a test error:</span>
        {TEST_ERRORS.map(({ name, label }) => (
          <button
            key={name}
            disabled={busy}
            onClick={() => run(async () => setSelectedId(await api.triggerError(name)))}
          >
            {label}
          </button>
        ))}
      </section>

      {connectionError && (
        <p className="notice error" role="alert">
          {connectionError}
        </p>
      )}
      {actionError && (
        <p className="notice error" role="alert">
          {actionError}
        </p>
      )}

      <div className="layout">
        <nav aria-label="Incidents">
          {incidents?.length === 0 && (
            <p className="muted">No incidents. Create a test error to start.</p>
          )}
          {incidents?.map((incident) => (
            <button
              key={incident.id}
              className="incident"
              aria-current={incident.id === selectedId}
              onClick={() => setSelectedId(incident.id)}
            >
              <strong>{incident.title}</strong>
              <span>
                <span className="status" data-status={incident.status}>
                  {incident.status.replaceAll('_', ' ')}
                </span>{' '}
                {incident.occurrences}×
              </span>
            </button>
          ))}
        </nav>

        {selected ? (
          <IncidentDetail
            key={selected.id}
            incident={selected}
            githubRepository={config?.github_repository ?? null}
            busy={busy}
            onAnalyze={() => run(() => api.analyze(selected.id))}
            onDecide={(approved) => run(() => api.decide(selected.id, approved))}
            onResolve={() => run(() => api.resolve(selected.id))}
          />
        ) : (
          !!incidents?.length && <p className="muted">Select an incident.</p>
        )}
      </div>
    </main>
  )
}
