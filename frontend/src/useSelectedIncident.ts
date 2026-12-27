import { useSyncExternalStore } from 'react'

function subscribe(onChange: () => void) {
  window.addEventListener('hashchange', onChange)
  return () => window.removeEventListener('hashchange', onChange)
}

function read(): number | null {
  const match = /^#\/incidents\/(\d+)$/.exec(window.location.hash)
  return match ? Number(match[1]) : null
}

/** The selection lives in the URL, so reload, links, and the back button work. */
export function useSelectedIncident() {
  const selectedId = useSyncExternalStore(subscribe, read)
  const select = (id: number | null) => {
    window.location.hash = id === null ? '/' : `/incidents/${id}`
  }
  return [selectedId, select] as const
}
