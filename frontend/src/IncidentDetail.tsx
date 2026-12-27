import type { Incident } from './api'

interface Props {
  incident: Incident
  githubRepository: string | null
  busy: boolean
  onAnalyze: () => void
  onDecide: (approved: boolean) => void
  onResolve: () => void
}

export default function IncidentDetail({
  incident,
  githubRepository,
  busy,
  onAnalyze,
  onDecide,
  onResolve,
}: Props) {
  const { status, analysis, evidence, issue_draft: draft } = incident
  const canAnalyze = ['open', 'rejected', 'failed'].includes(status)
  const canResolve = !['analyzing', 'creating_issue', 'resolved'].includes(status)

  return (
    <article className="panel">
      <header>
        <h2>{incident.title}</h2>
        <p>{incident.message}</p>
        <p className="muted">
          Incident {incident.id} · from {incident.source} · seen {incident.occurrences}×
        </p>
      </header>

      {incident.error && (
        <p className="notice error" role="alert">
          {incident.error}
        </p>
      )}
      {status === 'analyzing' && (
        <p className="notice" role="status">
          The agent is working…
        </p>
      )}
      {status === 'approved' && (
        <p className="notice" role="status">
          {incident.issue_url ? (
            <>
              Issue created:{' '}
              <a href={incident.issue_url} target="_blank" rel="noopener">
                {incident.issue_url}
              </a>
            </>
          ) : (
            'Approved. GitHub is not connected, so no issue was created.'
          )}
        </p>
      )}

      {analysis && (
        <section>
          <h3>Root cause</h3>
          <p>{analysis.root_cause}</p>
          <h3>Fix plan</h3>
          <ol>
            {analysis.fix_plan.map((step, index) => (
              <li key={index}>{step}</li>
            ))}
          </ol>
          <p className="muted">
            Confidence: {analysis.confidence} · Analyzed by {incident.analyzed_by}
          </p>
          {draft && (
            // The key opens it for the review and closes it after the decision
            <details key={status} open={status === 'awaiting_approval'}>
              <summary>GitHub issue draft</summary>
              <pre>{`${draft.title}\n\n${draft.body}`}</pre>
            </details>
          )}
        </section>
      )}

      <div className="actions">
        {canAnalyze && (
          <button className="primary" disabled={busy} onClick={onAnalyze}>
            {status === 'open' ? 'Analyze' : 'Analyze again'}
          </button>
        )}
        {status === 'awaiting_approval' && (
          <>
            <button className="primary" disabled={busy} onClick={() => onDecide(true)}>
              {githubRepository
                ? `Approve and create issue in ${githubRepository}`
                : 'Approve (dry run)'}
            </button>
            <button disabled={busy} onClick={() => onDecide(false)}>
              Reject
            </button>
          </>
        )}
        {canResolve && (
          <button disabled={busy} onClick={onResolve}>
            Mark as resolved
          </button>
        )}
      </div>

      <section>
        <h3>Evidence</h3>
        {evidence.location && (
          <p>
            <code>{evidence.location}</code>
          </p>
        )}
        {evidence.source_code && <pre>{evidence.source_code}</pre>}
        {evidence.traceback && (
          <details>
            <summary>Traceback</summary>
            <pre>{evidence.traceback}</pre>
          </details>
        )}
        {evidence.logs.length > 0 && (
          <details>
            <summary>Logs of the request</summary>
            <pre>{evidence.logs.map((log) => `${log.level} ${log.message}`).join('\n')}</pre>
          </details>
        )}
        {evidence.alert && <pre>{JSON.stringify(evidence.alert, null, 2)}</pre>}
      </section>
    </article>
  )
}
