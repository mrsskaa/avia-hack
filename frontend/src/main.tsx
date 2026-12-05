import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from '@/App'
import '@/styles/northway.css'

document.documentElement.dataset.theme = 'light'
try {
  localStorage.removeItem('nw-theme')
} catch {
  // Хранилище может быть недоступно в приватном режиме.
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>,
)
