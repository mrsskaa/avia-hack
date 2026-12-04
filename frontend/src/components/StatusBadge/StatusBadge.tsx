import type { ShipmentStatus } from '@/types/northay'
import { STATUS_META } from '@/utils/northay'
import { Icon, type IconName } from '@/components/Icon/Icon'
import styles from './StatusBadge.module.css'

const ICON: Record<ShipmentStatus, IconName> = {
  on_track: 'check',
  risk: 'alert',
  delayed: 'clock',
  delivered: 'check',
  no_data: 'cloudOff',
}

export function StatusBadge({ status }: { status: ShipmentStatus }) {
  const meta = STATUS_META[status]
  return (
    <span className={`${styles.badge} ${styles[meta.tone]}`}>
      <Icon name={ICON[status]} size={14} />
      {meta.label}
    </span>
  )
}
