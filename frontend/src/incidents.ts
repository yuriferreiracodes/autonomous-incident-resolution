// Pure functions: how the UI reads an incident. No React here.
import type { Incident, IncidentStatus } from './api'

export type Tone = 'neutral' | 'accent' | 'success' | 'warning' | 'critical'

export const STATUS: Record<IncidentStatus, { label: string; tone: Tone }> = {
  open: { label: 'Open', tone: 'critical' },
  analyzing: { label: 'Analyzing', tone: 'accent' },
  awaiting_approval: { label: 'Needs approval', tone: 'warning' },
  creating_issue: { label: 'Creating issue', tone: 'accent' },
  approved: { label: 'Approved', tone: 'success' },
  rejected: { label: 'Rejected', tone: 'neutral' },
  failed: { label: 'Failed', tone: 'critical' },
  resolved: { label: 'Resolved', tone: 'success' },
}

export type View = 'active' | 'approval' | 'resolved' | 'all'

export const VIEWS: Record<View, { label: string; matches: (incident: Incident) => boolean }> = {
  active: { label: 'Active', matches: ({ status }) => status !== 'resolved' },
  approval: { label: 'Needs approval', matches: ({ status }) => status === 'awaiting_approval' },
  resolved: { label: 'Resolved', matches: ({ status }) => status === 'resolved' },
  all: { label: 'All incidents', matches: () => true },
}

// The list shows first what needs a person
const GROUPS: { label: string; statuses: IncidentStatus[] }[] = [
  { label: 'Needs approval', statuses: ['awaiting_approval'] },
  { label: 'In progress', statuses: ['analyzing', 'creating_issue'] },
  { label: 'To analyze', statuses: ['open', 'failed', 'rejected'] },
  { label: 'Approved', statuses: ['approved'] },
  { label: 'Resolved', statuses: ['resolved'] },
]

export function groupIncidents(incidents: Incident[]) {
  return GROUPS.map(({ label, statuses }) => ({
    label,
    items: incidents.filter(({ status }) => statuses.includes(status)),
  })).filter(({ items }) => items.length > 0)
}

export const canAnalyze = ({ status }: Incident) =>
  ['open', 'rejected', 'failed'].includes(status)
export const canResolve = ({ status }: Incident) =>
  !['analyzing', 'creating_issue', 'resolved'].includes(status)

export type StepState = 'done' | 'current' | 'running' | 'failed' | 'stopped' | 'skipped' | 'todo'
export interface Step {
  state: StepState
  note: string
}

/** Where the incident is in the workflow: detect, analyze, approve, create issue. */
export function workflowSteps(incident: Incident): Step[] {
  const step = (state: StepState, note: string): Step => ({ state, note })
  const detected = step('done', incident.source === 'app' ? 'Exception caught' : 'Alert received')
  const analyzed = step('done', 'Root cause found')
  const waiting = step('todo', 'Waiting')

  switch (incident.status) {
    case 'open':
      return [detected, step('current', 'Ready to start'), waiting, waiting]
    case 'analyzing':
      return [detected, step('running', 'Reading evidence'), waiting, waiting]
    case 'awaiting_approval':
      return [
        detected,
        analyzed,
        step('current', 'Your decision'),
        incident.error ? step('failed', 'Last try failed') : waiting,
      ]
    case 'creating_issue':
      return [detected, analyzed, step('done', 'Approved'), step('running', 'Sending')]
    case 'approved':
      return [
        detected,
        analyzed,
        step('done', 'Approved'),
        incident.issue_url ? step('done', 'Issue created') : step('skipped', 'Dry run'),
      ]
    case 'rejected':
      return [detected, analyzed, step('stopped', 'Rejected'), step('skipped', 'Not sent')]
    case 'failed':
      // A new analysis clears the old one. If there is one, the last step failed.
      return incident.analysis
        ? [detected, analyzed, step('done', 'Approved'), step('failed', 'Interrupted')]
        : [detected, step('failed', 'Failed'), waiting, waiting]
    case 'resolved': {
      // The API does not keep the decision, so only an issue proves the approval
      const sent = Boolean(incident.issue_url)
      return [
        detected,
        incident.analysis ? analyzed : step('skipped', 'Not needed'),
        sent ? step('done', 'Approved') : step('skipped', 'No record'),
        sent ? step('done', 'Issue created') : step('skipped', 'No issue'),
      ]
    }
  }
}

const relative = new Intl.RelativeTimeFormat('en', { numeric: 'auto', style: 'narrow' })
const absolute = new Intl.DateTimeFormat('en', { dateStyle: 'medium', timeStyle: 'medium' })

export function timeAgo(iso: string): string {
  const seconds = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000)
  if (seconds < 60) return 'just now'
  if (seconds < 3600) return relative.format(-Math.floor(seconds / 60), 'minute')
  if (seconds < 86400) return relative.format(-Math.floor(seconds / 3600), 'hour')
  return relative.format(-Math.floor(seconds / 86400), 'day')
}

export const fullTime = (iso: string) => absolute.format(new Date(iso))
