import { useCallback, useEffect, useRef, useState } from 'react'
import { Menu, Search, TriangleAlert, X } from 'lucide-react'
import * as api from './api'
import type { AppConfig, Incident } from './api'
import IncidentDetail from './components/IncidentDetail'
import IncidentList from './components/IncidentList'
import Overview from './components/Overview'
import Sidebar from './components/Sidebar'
import { groupIncidents, VIEWS, type View } from './incidents'
import { useSelectedIncident } from './useSelectedIncident'

const REFRESH_MS = 2000

const messageOf = (error: unknown) => (error instanceof Error ? error.message : String(error))

export default function App() {
  // null means "not loaded yet"
  const [incidents, setIncidents] = useState<Incident[] | null>(null)
  const [config, setConfig] = useState<AppConfig | null>(null)
  const [selectedId, select] = useSelectedIncident()
  const [view, setView] = useState<View>('active')
  const [query, setQuery] = useState('')
  const [menuOpen, setMenuOpen] = useState(false)
  // The name of the running action, so only its button shows a spinner
  const [pending, setPending] = useState<string | null>(null)
  const [actionError, setActionError] = useState('')
  const [connectionError, setConnectionError] = useState('')
  const searchInput = useRef<HTMLInputElement>(null)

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

  async function run(name: string, action: () => Promise<unknown>) {
    setPending(name)
    setActionError('')
    try {
      await action()
    } catch (error) {
      setActionError(messageOf(error))
    }
    await refresh()
    setPending(null)
  }

  const text = query.trim().toLowerCase()
  const visible =
    incidents?.filter(
      (incident) =>
        VIEWS[view].matches(incident) &&
        `inc-${incident.id} ${incident.title} ${incident.message}`.toLowerCase().includes(text),
    ) ?? null
  const selected = incidents?.find(({ id }) => id === selectedId)

  // No dependency list: the handler always sees the current list and selection
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') setMenuOpen(false)
      const typing = event.target instanceof HTMLInputElement
      if (typing || event.metaKey || event.ctrlKey || event.altKey) return

      if (event.key === '/') {
        event.preventDefault()
        searchInput.current?.focus()
      }
      if (event.key === 'j' || event.key === 'k') {
        const ids = groupIncidents(visible ?? []).flatMap(({ items }) => items.map(({ id }) => id))
        const current = ids.indexOf(selectedId ?? -1)
        const next = current === -1 ? 0 : current + (event.key === 'j' ? 1 : -1)
        if (ids[next] !== undefined) select(ids[next])
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  })

  function changeView(next: View) {
    setView(next)
    setMenuOpen(false)
    select(null)
  }

  function triggerError(name: string) {
    setMenuOpen(false)
    void run(name, async () => {
      const id = await api.triggerError(name)
      setView('active')
      setQuery('')
      select(id)
    })
  }

  return (
    <div className="app" data-detail={selectedId !== null}>
      <aside className="sidebar" id="menu" data-open={menuOpen}>
        <Sidebar
          view={view}
          incidents={incidents}
          config={config}
          online={!connectionError}
          pending={pending}
          onView={changeView}
          onTrigger={triggerError}
        />
      </aside>
      {menuOpen && <div className="backdrop" onClick={() => setMenuOpen(false)} />}

      <section className="list" aria-label={VIEWS[view].label}>
        <header>
          <button
            className="button ghost menu"
            aria-label="Menu"
            aria-expanded={menuOpen}
            aria-controls="menu"
            onClick={() => setMenuOpen(true)}
          >
            <Menu size={18} aria-hidden />
          </button>
          <h2>{VIEWS[view].label}</h2>
          <label className="search">
            <Search size={14} aria-hidden />
            <input
              ref={searchInput}
              value={query}
              placeholder="Search"
              aria-label="Search incidents"
              onChange={(event) => setQuery(event.target.value)}
              onKeyDown={(event) => event.key === 'Escape' && event.currentTarget.blur()}
            />
            <kbd>/</kbd>
          </label>
        </header>
        <div className="list-scroll">
          {incidents === null && connectionError ? (
            <p className="empty">Trying to connect…</p>
          ) : (
            <IncidentList
              incidents={visible}
              searching={text !== ''}
              selectedId={selectedId}
              onSelect={select}
            />
          )}
        </div>
      </section>

      <main>
        {selected ? (
          <IncidentDetail
            key={selected.id}
            incident={selected}
            githubRepository={config?.github_repository ?? null}
            pending={pending}
            onBack={() => select(null)}
            onAnalyze={() => run('analyze', () => api.analyze(selected.id))}
            onDecide={(approved) =>
              run(approved ? 'approve' : 'reject', () => api.decide(selected.id, approved))
            }
            onResolve={() => run('resolve', () => api.resolve(selected.id))}
          />
        ) : (
          incidents &&
          (selectedId === null ? (
            <Overview incidents={incidents} />
          ) : (
            <div className="empty">
              <p>Incident {selectedId} was not found.</p>
              <button className="button" onClick={() => select(null)}>
                Back to incidents
              </button>
            </div>
          ))
        )}
      </main>

      <div className="toasts">
        {connectionError && (
          <p className="toast" role="alert">
            <TriangleAlert size={16} aria-hidden /> {connectionError}
          </p>
        )}
        {actionError && (
          <p className="toast" role="alert">
            <TriangleAlert size={16} aria-hidden /> {actionError}
            <button className="button ghost" aria-label="Close" onClick={() => setActionError('')}>
              <X size={16} aria-hidden />
            </button>
          </p>
        )}
      </div>
    </div>
  )
}
