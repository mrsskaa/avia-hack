import { useEffect, useRef, useState } from 'react'
import { api } from '@/api/client'
import type { ApiAssistantAnswer, ApiAssistantMessage } from '@/api/types'
import { Icon } from '@/components/Icon'

const QUESTIONS = [
  'Почему эта поставка под риском?',
  'Почему этот вариант лучше?',
  'Что если отправить на неделю позже?',
]

const SOURCES: Record<string, string> = {
  get_shipment: 'Карточка поставки',
  get_calculation: 'Расчёт вариантов',
  get_forecast: 'Прогноз',
  get_assumptions: 'Допущения',
  what_if: 'Пробный расчёт',
}

interface Turn {
  question: string
  reply: ApiAssistantAnswer
}

interface Props {
  shipmentId: string
  asOf: string
  calculationId: string | null
  variantId?: string
}

export function ShipmentAssistant({
  shipmentId,
  asOf,
  calculationId,
  variantId,
}: Props) {
  const [turns, setTurns] = useState<Turn[]>([])
  const [input, setInput] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const request = useRef<AbortController | null>(null)

  useEffect(() => () => request.current?.abort(), [])

  async function ask(raw: string) {
    const question = raw.trim()
    if (!question || request.current) return
    const controller = new AbortController()
    request.current = controller
    setPending(true)
    setError('')
    setInput(question)
    const history = turns.slice(-3).flatMap<ApiAssistantMessage>((turn) => [
      { role: 'user', content: turn.question },
      { role: 'assistant', content: turn.reply.answer.slice(0, 4000) },
    ])
    try {
      const reply = await api.askAssistant(
        {
          shipment_id: shipmentId,
          question,
          calculation_id: calculationId,
          history,
        },
        asOf,
        variantId,
        controller.signal,
      )
      setTurns((previous) => [...previous, { question, reply }])
      setInput('')
    } catch (e) {
      if ((e as Error).name !== 'AbortError') {
        setError('Не удалось получить ответ. Попробуйте ещё раз.')
      }
    } finally {
      request.current = null
      if (!controller.signal.aborted) setPending(false)
    }
  }

  return (
    <details className="shipment-assistant">
      <summary className="agent-btn">
        <span className="agent-ic">
          <Icon name="agent" />
        </span>
        <span className="agent-tx">
          <b>Спросить Northway</b>
          <small>ИИ-помощник объяснит расчёт по поставке</small>
        </span>
        <span className="agent-chev" aria-hidden="true">
          <Icon name="right" />
        </span>
      </summary>
      <div className="agent-panel">
        <div className="assistant-suggestions">
          {QUESTIONS.map((question) => (
            <button
              type="button"
              className="btn btn-outline btn-sm"
              key={question}
              disabled={pending}
              onClick={() => void ask(question)}
            >
              {question}
            </button>
          ))}
        </div>
        <div
          role="log"
          aria-label="Ответы Northway"
          className="assistant-replies"
        >
          {turns.map(({ question, reply }, index) => (
            <div className="agent-turn" key={index}>
              <p className="agent-q">{question}</p>
              <div className="agent-a">
                <span className="agent-ic sm">
                  <Icon name="agent" />
                </span>
                <div>
                  <p>{reply.answer}</p>
                  {reply.mode === 'fallback' && (
                    <p className="note">Шаблонный ответ</p>
                  )}
                  {reply.facts.length > 0 && (
                    <ul className="note">
                      {reply.facts.map(({ label, value, source }) => (
                        <li key={JSON.stringify([label, value, source])}>
                          {label}: {value} · {SOURCES[source] ?? source}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
        <form
          className="assistant-question"
          onSubmit={(event) => {
            event.preventDefault()
            void ask(input)
          }}
        >
          <input
            aria-label="Вопрос о поставке"
            placeholder="Вопрос о поставке"
            maxLength={500}
            disabled={pending}
            value={input}
            onChange={(event) => setInput(event.target.value)}
          />
          <button
            className="agent-send"
            disabled={pending || !input.trim()}
            type="submit"
            aria-label="Спросить"
          >
            <Icon name="send" />
          </button>
        </form>
        {pending && (
          <p role="status" className="note agent-typing">
            <span className="dots" aria-hidden="true">
              <i></i>
              <i></i>
              <i></i>
            </span>
            Northway готовит ответ…
          </p>
        )}
        {error && (
          <p role="alert" className="note">
            {error}
          </p>
        )}
      </div>
    </details>
  )
}
