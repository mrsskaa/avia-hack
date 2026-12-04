export const fmt = (n: number): string => n.toLocaleString('ru-RU')

export const mln = (n: number): string =>
  n.toLocaleString('ru-RU', {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  }) + ' млн ₽'
