import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { AppProvider } from './AppProvider'
import { useApp } from './appContext'
import { AppTopBar } from './AppTopBar'
import { MapView } from './MapView'
import { ScenariosView } from './ScenariosView'
import { TableView } from './TableView'

function Workspace() {
  const { view, sel, select, toast, toastOn } = useApp()
  const [menuOpen, setMenuOpen] = useState(false)

  useEffect(() => {
    document.title = 'Northway — оперативная карта'
    document.body.classList.add('mode-app')
    return () => document.body.classList.remove('mode-app')
  }, [])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return
      if (menuOpen) setMenuOpen(false)
      else if (sel) select(null)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [menuOpen, sel, select])

  return (
    <>
      <div className="app enter" aria-label="Northway: рабочее место">
        <AppTopBar menuOpen={menuOpen} onMenu={setMenuOpen} />
        <div className="body">
          <MapView />
          {view === 'table' && (
            <div className="view">
              <TableView />
            </div>
          )}
          {view === 'scn' && (
            <div className="view">
              <ScenariosView />
            </div>
          )}
        </div>
      </div>
      <div
        className={`toast ${toastOn ? 'on' : ''}`}
        role="status"
        aria-live="polite"
      >
        {toast}
      </div>
    </>
  )
}

export function AppPage() {
  const [params] = useSearchParams()
  return (
    <AppProvider initialSel={params.get('s')}>
      <Workspace />
    </AppProvider>
  )
}
