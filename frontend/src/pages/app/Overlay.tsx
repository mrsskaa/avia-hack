import { Icon } from '@/components/Icon'
import { useApp } from './appContext'

export function Overlay() {
  const { st, demoState } = useApp()
  if (st !== 'calc' && st !== 'srcerr')
    return <div className="fp overlay-c" hidden />
  return (
    <div className="fp overlay-c">
      <div className="si2">
        <Icon name={st === 'calc' ? 'flask' : 'cloud'} />
      </div>
      {st === 'calc' ? (
        <>
          <h3>Пересчитываем прогноз и варианты</h3>
          <p>
            Карту можно двигать. Прежний результат сохранён до окончания
            расчёта.
          </p>
          <div className="prog">
            <i></i>
          </div>
        </>
      ) : (
        <>
          <h3>Источник гидроданных недоступен</h3>
          <p>
            Это техническая ошибка, а не высокий риск. Показан последний
            сохранённый прогноз на 05.08, 06:00.
          </p>
          <button
            className="btn btn-primary btn-sm"
            onClick={() => demoState('calc')}
          >
            Повторить
          </button>
        </>
      )}
    </div>
  )
}
