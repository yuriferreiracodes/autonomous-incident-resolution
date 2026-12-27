import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource-variable/inter'
import '@fontsource-variable/geist-mono'
import App from './App'
import Shop from './Shop'
import './style.css'
import './shop.css'
import { useHash } from './useHash'

function Root() {
  return useHash() === '#/shop' ? <Shop /> : <App />
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Root />
  </StrictMode>,
)
