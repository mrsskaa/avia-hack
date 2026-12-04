import { Icon } from '@/components/Icon'
import { ST } from '@/data/northway'
import type { Status } from '@/data/northway'

export function StatusBadge({ status }: { status: Status }) {
  const [label, tone, icon] = ST[status]
  return (
    <span className={`badge b-${tone}`}>
      <Icon name={icon} />
      {label}
    </span>
  )
}
