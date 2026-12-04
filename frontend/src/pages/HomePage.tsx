import { useRef } from 'react'
import { useReveal } from '@/hooks/useReveal'
import { FinalCta, PreviewCta } from './landing/ClosingSections'
import { DemoStory } from './landing/DemoStory'
import { Features } from './landing/Features'
import { Hero } from './landing/Hero'
import { HowItWorks } from './landing/HowItWorks'
import { ProblemSection } from './landing/ProblemSection'

/** Лендинг Northay. */
export function HomePage() {
  const ref = useRef<HTMLDivElement>(null)
  useReveal(ref)
  return (
    <div ref={ref}>
      <Hero />
      <ProblemSection />
      <HowItWorks />
      <Features />
      <DemoStory />
      <PreviewCta />
      <FinalCta />
    </div>
  )
}
