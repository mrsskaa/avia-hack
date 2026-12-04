import type { CSSProperties } from 'react'
import { ST, SH, VARS } from '@/data/northway'
import type { Tone } from '@/data/northway'
import { RouteMap } from '@/map/RouteMap'
import type { PaintOptions } from '@/map/paint'
import { Wordmark } from '@/components/Wordmark'

const MINI_MAP: PaintOptions = {
  sel: 'NH-014',
  compact: true,
  fit: 'all',
  pad: { tl: [280, 20], br: [330, 20] },
}
const TONE_TEXT: Record<Tone, string> = {
  bad: '#E0393F',
  warn: '#C27A00',
  ok: '#14A05C',
  none: '#5F6A79',
  done: '#6E7889',
}
const PANEL: CSSProperties = {
  position: 'absolute',
  top: 12,
  bottom: 12,
  background: '#fff',
  borderRadius: 14,
  boxShadow: '0 8px 24px rgba(0,80,130,.12)',
}

/** Упрощённое превью рабочего экрана для лендинга. */
export function AppMini() {
  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        display: 'grid',
        gridTemplateRows: '44px 1fr',
        background: '#EEF4F9',
        fontSize: 11,
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 14,
          padding: '0 14px',
          background: '#fff',
          borderBottom: '1px solid #E4EAF0',
        }}
      >
        <Wordmark href="#top" style={{ fontSize: 15 }} />
        <span
          style={{
            padding: '4px 10px',
            borderRadius: 8,
            background: '#F5F8FB',
            fontWeight: 700,
          }}
        >
          Оперативная карта
        </span>
        <span style={{ color: '#6E7889', fontWeight: 700 }}>Поставки</span>
        <span style={{ color: '#6E7889', fontWeight: 700 }}>Сценарии</span>
        <span style={{ marginLeft: 'auto', color: '#14A05C', fontWeight: 700 }}>
          ● Прогноз на 05.08
        </span>
      </div>
      <div style={{ position: 'relative' }}>
        <RouteMap options={MINI_MAP} />
        <div
          style={{
            ...PANEL,
            left: 12,
            width: '24%',
            padding: 10,
            display: 'flex',
            flexDirection: 'column',
            gap: 6,
          }}
        >
          <b style={{ fontSize: 12, color: '#2B2D30' }}>Поставки</b>
          {SH.slice(0, 5).map((s) => {
            const active = s.id === 'NH-014'
            return (
              <div
                key={s.id}
                style={{
                  padding: '7px 8px',
                  borderRadius: 9,
                  background: active ? '#F1FAFF' : '#F5F8FB',
                  border: `1.5px solid ${active ? '#1EAFF7' : 'transparent'}`,
                }}
              >
                <b style={{ color: '#2B2D30' }}>{s.id}</b> · {s.g}
                <br />
                <span
                  style={{ color: TONE_TEXT[ST[s.st][1]], fontWeight: 700 }}
                >
                  {ST[s.st][0]}
                </span>
              </div>
            )
          })}
        </div>
        <div style={{ ...PANEL, right: 12, width: '28%', padding: 12 }}>
          <b style={{ fontSize: 13, color: '#2B2D30' }}>
            NH-014 · Дизельное топливо
          </b>
          <div
            style={{
              marginTop: 8,
              padding: 10,
              borderRadius: 10,
              background: 'linear-gradient(135deg,#FFF6E6,#FFEBC4)',
            }}
          >
            <span style={{ color: '#C27A00', fontWeight: 800, fontSize: 10 }}>
              ОКНО ПРОХОДА
            </span>
            <div style={{ fontSize: 20, fontWeight: 800, color: '#2B2D30' }}>
              9 дней
            </div>
          </div>
          {VARS['NH-014'].slice(1).map((v, i) => (
            <div
              key={v.id}
              style={{
                marginTop: 6,
                padding: 8,
                borderRadius: 9,
                border: `1.5px solid ${i === 0 ? '#00B4FB' : '#E4EAF0'}`,
              }}
            >
              <b style={{ color: '#2B2D30' }}>{v.t}</b> · {v.d}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
