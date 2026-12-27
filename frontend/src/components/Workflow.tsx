import { Check, Minus, Radar, Sparkles, UserCheck, X } from 'lucide-react'
import type { Incident } from '../api'
import { workflowSteps, type StepState } from '../incidents'
import GitHubMark from './GitHubMark'

export const STAGES = [
  { name: 'Detect', actor: 'App', icon: Radar },
  { name: 'Analyze', actor: 'Agent', icon: Sparkles },
  { name: 'Approve', actor: 'Human', icon: UserCheck },
  { name: 'Create issue', actor: 'GitHub', icon: GitHubMark },
]

const BADGES: Partial<Record<StepState, typeof Check>> = {
  done: Check,
  failed: X,
  stopped: X,
  skipped: Minus,
}

/** The agent run of one incident. */
export default function Workflow({ incident }: { incident: Incident }) {
  const steps = workflowSteps(incident)
  return (
    <ol className="workflow" aria-label="Workflow">
      {STAGES.map(({ name, actor, icon: Icon }, index) => {
        const { state, note } = steps[index]
        const Badge = BADGES[state]
        return (
          <li key={name} data-state={state} aria-current={state === 'current' ? 'step' : undefined}>
            <span className="node">
              <Icon size={16} aria-hidden />
              {Badge && (
                <span className="badge">
                  <Badge size={10} strokeWidth={3} aria-hidden />
                </span>
              )}
            </span>
            <span className="step-text">
              <strong>{name}</strong>
              <span>
                <span className="actor">{actor} · </span>
                {note}
              </span>
            </span>
          </li>
        )
      })}
    </ol>
  )
}
