import type { MouseEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Features } from './Features'
import { Final } from './Final'
import { Footer } from './Footer'
import { Hero } from './Hero'
import { HowItWorks } from './HowItWorks'
import { LandingHeader } from './LandingHeader'
import { Demo } from './Demo'
import { Preview } from './Preview'
import { Problem } from './Problem'
import { openAppWithMorph } from './openApp'
import { useLandingEffects } from './useLandingEffects'

export function LandingPage() {
  const navigate = useNavigate()
  useLandingEffects()

  const onClick = (e: MouseEvent<HTMLDivElement>) => {
    const link = (e.target as HTMLElement).closest<HTMLAnchorElement>(
      '[data-open-app]',
    )
    if (!link) return
    e.preventDefault()
    const to = link.getAttribute('href') ?? '/app'
    openAppWithMorph(link, () => navigate(to))
  }

  return (
    <div id="landing" onClick={onClick}>
      <LandingHeader />
      <main id="main">
        <Hero />
        <Problem />
        <div className="stage">
          <HowItWorks />
          <Features />
        </div>
        <Demo />
        <Preview />
        <Final />
      </main>
      <Footer />
    </div>
  )
}
