export const fmt = (n: number): string => n.toLocaleString('ru-RU')

/** Миллионы рублей; null — стоимость неизвестна (не путать с нулём). */
export const mln = (n: number | null): string =>
  n === null
    ? 'неизвестна'
    : n.toLocaleString('ru-RU', {
        minimumFractionDigits: 1,
        maximumFractionDigits: 1,
      }) + ' млн ₽'

/** ISO-дата → «дд.мм», год добавляется, если он не текущей навигации. */
export const dm = (iso: string | null | undefined, year = 2026): string => {
  if (!iso) return '—'
  const [y, m, d] = iso.slice(0, 10).split('-')
  return `${d}.${m}` + (Number(y) !== year ? `.${y}` : '')
}

export const daysBetween = (a: string, b: string): number =>
  Math.round(
    (Date.parse(b.slice(0, 10)) - Date.parse(a.slice(0, 10))) / 86_400_000,
  )
