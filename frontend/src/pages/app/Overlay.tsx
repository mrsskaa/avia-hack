import { Icon } from '@/components/Icon'
import { useApp } from './appContext'

export function Overlay() {
  const { st, error, retry } = useApp()
  if (st !== 'calc' && st !== 'srcerr')
    return <div className="fp overlay-c" hidden />
  return (
    <div className="fp overlay-c" role={st === 'srcerr' ? 'alert' : 'status'}>
      <div className="si2">
        <Icon name={st === 'calc' ? 'flask' : 'cloud'} />
      </div>
      {st === 'calc' ? (
        <>
          <h3>Пересчитываем срез и варианты</h3>
          <p>
            Карту можно двигать. Прежний результат показан до окончания расчёта.
          </p>
          <div className="prog">
            <i></i>
          </div>
        </>
      ) : (
        <>
          <h3>Сервер Northway недоступен</h3>
          <p>
            Причина: {error ?? 'нет ответа API'}. Это техническая ошибка, а не
            высокий риск. Подставных данных нет: повторите запрос.
          </p>
          <button className="btn btn-primary btn-sm" onClick={retry}>
            Повторить
          </button>
        </>
      )}
    </div>
  )
}
