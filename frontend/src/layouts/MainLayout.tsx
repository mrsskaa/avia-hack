import { Outlet } from 'react-router-dom'
import { Footer } from '@/components/Footer/Footer'
import { Header } from '@/components/Header/Header'

/** Оболочка лендинга: фиксированный хедер, контент, футер. */
export function MainLayout() {
  return (
    <>
      <a className="visually-hidden" href="#main">
        Перейти к содержанию
      </a>
      <Header />
      <main id="main">
        <Outlet />
      </main>
      <Footer />
    </>
  )
}
