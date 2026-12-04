import { Route, Routes } from 'react-router-dom'
import { AppPage } from '@/pages/AppPage'
import { HomePage } from '@/pages/HomePage'
import { NotFoundPage } from '@/pages/NotFoundPage'

export function AppRouter() {
  return (
    <Routes>
      <Route index element={<HomePage />} />
      <Route path="app" element={<AppPage />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
