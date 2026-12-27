import { useSyncExternalStore } from 'react'

function subscribe(onChange: () => void) {
  window.addEventListener('hashchange', onChange)
  return () => window.removeEventListener('hashchange', onChange)
}

/** The page lives in the URL hash: #/shop, #/incidents/12, or nothing. */
export const useHash = () => useSyncExternalStore(subscribe, () => window.location.hash)
