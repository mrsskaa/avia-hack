import logoUrl from '@/assets/northay-logo.svg'

interface LogoProps {
  height?: number
}

/** Логотип Northay: «North» — голубой, «ay» — чёрный. Пропорции не меняются. */
export function Logo({ height = 26 }: LogoProps) {
  return (
    <img
      src={logoUrl}
      alt="Northay"
      height={height}
      width={Math.round((height * 95) / 23)}
      style={{ display: 'block' }}
    />
  )
}
