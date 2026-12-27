import {
  Activity,
  CircleCheck,
  Divide,
  Inbox,
  KeyRound,
  Layers,
  LoaderCircle,
  ShieldCheck,
  Store,
  Timer,
} from 'lucide-react'
import type { AppConfig, Incident } from '../api'
import { VIEWS, type View } from '../incidents'

const VIEW_ICONS = { active: Inbox, approval: ShieldCheck, resolved: CircleCheck, all: Layers }

const TEST_ERRORS = [
  { name: 'division', label: 'Division by zero', icon: Divide },
  { name: 'missing-key', label: 'Missing key', icon: KeyRound },
  { name: 'timeout', label: 'Service timeout', icon: Timer },
]

interface Props {
  view: View
  incidents: Incident[] | null
  config: AppConfig | null
  online: boolean
  pending: string | null
  onView: (view: View) => void
  onTrigger: (name: string) => void
}

export default function Sidebar({
  view,
  incidents,
  config,
  online,
  pending,
  onView,
  onTrigger,
}: Props) {
  return (
    <>
      <div className="brand">
        <Activity size={18} aria-hidden />
        <h1>Incident Resolution</h1>
      </div>

      <nav aria-label="Views">
        {(Object.keys(VIEWS) as View[]).map((key) => {
          const Icon = VIEW_ICONS[key]
          const count = incidents?.filter(VIEWS[key].matches).length
          return (
            <button
              key={key}
              className="nav-item"
              aria-current={key === view ? 'page' : undefined}
              onClick={() => onView(key)}
            >
              <Icon size={16} aria-hidden />
              {VIEWS[key].label}
              <span className={`count ${key === 'approval' && count ? 'tone-warning' : ''}`}>
                {count}
              </span>
            </button>
          )
        })}
      </nav>

      <section aria-labelledby="demo">
        <h2 id="demo" className="side-title">
          Demo app
        </h2>
        <a className="nav-item" href="#/shop">
          <Store size={16} aria-hidden />
          Open the coffee shop
        </a>
      </section>

      <section aria-labelledby="simulate">
        <h2 id="simulate" className="side-title">
          Create a test error
        </h2>
        {TEST_ERRORS.map(({ name, label, icon: Icon }) => (
          <button
            key={name}
            className="nav-item"
            disabled={pending !== null}
            onClick={() => onTrigger(name)}
          >
            {pending === name ? (
              <LoaderCircle size={16} className="spin" aria-hidden />
            ) : (
              <Icon size={16} aria-hidden />
            )}
            {label}
          </button>
        ))}
      </section>

      <dl className="connections">
        <div>
          <dt>API</dt>
          <dd>
            <span className={`dot ${online ? 'tone-success' : 'tone-critical'}`} />
            {online ? 'Live' : 'Offline'}
          </dd>
        </div>
        <div>
          <dt>Analyzer</dt>
          <dd>{config?.analyzer ?? '–'}</dd>
        </div>
        <div>
          <dt>GitHub</dt>
          <dd>{config ? (config.github_repository ?? 'Not connected') : '–'}</dd>
        </div>
      </dl>
    </>
  )
}
