import { Route, Routes } from 'react-router-dom'
import { IconSprite } from '@/components/Icon'
import { AppPage } from '@/pages/app/AppPage'
import { LandingPage } from '@/pages/landing/LandingPage'
import { NotFoundPage } from '@/pages/NotFoundPage'

export default function App() {
  return (
    <>
      <IconSprite />
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/app" element={<AppPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </>
  )
}
