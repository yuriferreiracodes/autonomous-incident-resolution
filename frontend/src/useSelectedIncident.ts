import { useHash } from './useHash'

/** The selection lives in the URL, so reload, links, and the back button work. */
export function useSelectedIncident() {
  const match = /^#\/incidents\/(\d+)$/.exec(useHash())
  const selectedId = match ? Number(match[1]) : null
  const select = (id: number | null) => {
    window.location.hash = id === null ? '/' : `/incidents/${id}`
  }
  return [selectedId, select] as const
}
