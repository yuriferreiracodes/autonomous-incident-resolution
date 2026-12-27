import type { ReactNode } from 'react'
import { ArrowLeft, Check, LoaderCircle, Sparkles, TriangleAlert, X } from 'lucide-react'
import type { Incident } from '../api'
import { canAnalyze, canResolve } from '../incidents'
import Evidence from './Evidence'
import { StatusLabel } from './StatusIcon'
import Timeline from './Timeline'
import Workflow from './Workflow'

interface Props {
  incident: Incident
  githubRepository: string | null
  pending: string | null
  onBack: () => void
  onAnalyze: () => void
  onDecide: (approved: boolean) => void
  onResolve: () => void
}

const CONFIDENCE = { low: 1, medium: 2, high: 3 }

export default function IncidentDetail({
  incident,
  githubRepository,
  pending,
  onBack,
  onAnalyze,
  onDecide,
  onResolve,
}: Props) {
  const { status, analysis, issue_draft: draft } = incident
  const reviewing = status === 'awaiting_approval'
  const busy = pending !== null
  const icon = (action: string, idle: ReactNode) =>
    pending === action ? <LoaderCircle size={16} className="spin" aria-hidden /> : idle

  return (
    <article className="detail">
      <header className="detail-header">
        <button className="button ghost back" onClick={onBack}>
          <ArrowLeft size={16} aria-hidden /> Incidents
        </button>
        <div className="detail-status">
          <span className="muted">INC-{incident.id}</span>
          <StatusLabel status={status} />
        </div>
        <h2>{incident.title}</h2>
        <p className="muted">{incident.message}</p>
        <div className="actions">
          {canAnalyze(incident) && (
            <button className="button primary" disabled={busy} onClick={onAnalyze}>
              {icon('analyze', <Sparkles size={16} aria-hidden />)}
              {status === 'open' ? 'Analyze' : 'Analyze again'}
            </button>
          )}
          {canResolve(incident) && (
            <button className="button" disabled={busy} onClick={onResolve}>
              {icon('resolve', <Check size={16} aria-hidden />)}
              Mark as resolved
            </button>
          )}
        </div>
      </header>

      <Workflow incident={incident} />

      {incident.error && (
        <p className="notice" role="alert">
          <TriangleAlert size={16} aria-hidden /> {incident.error}
        </p>
      )}

      <div className="detail-body">
        <div className="detail-main">
          {status === 'analyzing' && (
            <div className="skeletons" role="status" aria-label="The agent is working">
              <div className="skeleton" style={{ width: '40%' }} />
              <div className="skeleton" style={{ width: '90%' }} />
              <div className="skeleton" style={{ width: '70%' }} />
            </div>
          )}

          {analysis && (
            <section>
              <h3>Root cause</h3>
              <p className="lead">{analysis.root_cause}</p>
              <h3>Fix plan</h3>
              <ol className="plan">
                {analysis.fix_plan.map((step, index) => (
                  <li key={index}>{step}</li>
                ))}
              </ol>
              <p className="muted confidence">
                <span className="meter" aria-hidden>
                  {[1, 2, 3].map((level) => (
                    <i key={level} data-on={level <= CONFIDENCE[analysis.confidence]} />
                  ))}
                </span>
                {analysis.confidence} confidence · {incident.analyzed_by}
              </p>
            </section>
          )}

          {draft && (
            // The key opens it for the review and closes it after the decision
            <details key={status} className="draft" open={reviewing} data-review={reviewing}>
              <summary>
                {reviewing ? 'Review the GitHub issue' : 'GitHub issue draft'}
                {reviewing && <span className="muted">This exact text will be sent</span>}
              </summary>
              <div className="draft-text" tabIndex={0} role="region" aria-label="Issue draft">
                <strong>{draft.title}</strong>
                <pre>{draft.body}</pre>
              </div>
              {reviewing && (
                <div className="actions">
                  <button className="button primary" disabled={busy} onClick={() => onDecide(true)}>
                    {icon('approve', <Check size={16} aria-hidden />)}
                    {githubRepository
                      ? `Approve and create issue in ${githubRepository}`
                      : 'Approve (dry run)'}
                  </button>
                  <button className="button" disabled={busy} onClick={() => onDecide(false)}>
                    {icon('reject', <X size={16} aria-hidden />)}
                    Reject
                  </button>
                </div>
              )}
            </details>
          )}

          <section>
            <h3>Evidence</h3>
            <Evidence evidence={incident.evidence} />
          </section>
        </div>

        <aside>
          <h3>Timeline</h3>
          <Timeline incident={incident} />
        </aside>
      </div>
    </article>
  )
}
