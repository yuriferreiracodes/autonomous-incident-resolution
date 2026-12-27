import {
  CircleAlert,
  CircleCheck,
  CircleDashed,
  CircleDot,
  CirclePause,
  CircleSlash,
  LoaderCircle,
} from 'lucide-react'
import type { IncidentStatus } from '../api'
import { STATUS } from '../incidents'

const ICONS = {
  open: CircleDot,
  analyzing: LoaderCircle,
  awaiting_approval: CirclePause,
  creating_issue: LoaderCircle,
  approved: CircleDashed,
  rejected: CircleSlash,
  failed: CircleAlert,
  resolved: CircleCheck,
}

export function StatusIcon({ status }: { status: IncidentStatus }) {
  const Icon = ICONS[status]
  return (
    <Icon
      size={16}
      aria-hidden
      className={`tone-${STATUS[status].tone} ${Icon === LoaderCircle ? 'spin' : ''}`}
    />
  )
}

export function StatusLabel({ status }: { status: IncidentStatus }) {
  return (
    <span className="status-label" data-status={status}>
      <StatusIcon status={status} />
      {STATUS[status].label}
    </span>
  )
}

