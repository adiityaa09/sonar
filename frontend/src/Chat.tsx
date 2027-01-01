import { useEffect, useRef, useState } from 'react'
import { ArrowUp, LoaderCircle, RotateCcw, Sparkles } from 'lucide-react'
import { chat, type Reply } from './api'
import { Tracks } from './Tracks'

type Exchange = { message: string; answer: Reply }

export function Chat() {
  const [turns, setTurns] = useState<Exchange[]>([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const active = useRef<AbortController | null>(null)
  const context = turns.at(-1)?.answer.context ?? null
  const latest = [...turns]
    .reverse()
    .find((t) => t.answer.results.length)?.answer
  useEffect(() => () => active.current?.abort(), [])

  function reset() {
    active.current?.abort()
    setTurns([])
    setBusy(false)
    setText('')
    setError('')
  }

  async function send(value: string) {
    const message = value.trim()
    if (!message || busy) return
    const controller = new AbortController()
    active.current = controller
    setBusy(true)
    setText(message)
    setError('')
    try {
      const answer = await chat(message, context, controller.signal)
      if (controller.signal.aborted) return
      setTurns([...turns.slice(-19), { message, answer }])
      setText('')
    } catch (e) {
      if (!controller.signal.aborted)
        setError(
          e instanceof TypeError
            ? 'Check that Sonar is running on port 8000.'
            : e instanceof Error
              ? e.message
              : 'Please retry.',
        )
    } finally {
      if (!controller.signal.aborted) setBusy(false)
    }
  }

  return (
    <section className="chat">
      <div className="chat-title">
        <strong>
          <Sparkles size={17} /> Sonar chat
        </strong>
        <button onClick={reset}>
          <RotateCcw size={15} /> New chat
        </button>
      </div>
      {!turns.length && (
        <p>
          What would you like to hear? Start with a mood, then refine the
          results.
        </p>
      )}
      {turns.length > 1 && (
        <details>
          <summary>Earlier messages ({turns.length - 1})</summary>
          {turns.slice(0, -1).map(({ message, answer }, i) => (
            <div key={i}>
              <b>{message}</b>
              <p>{answer.reply}</p>
            </div>
          ))}
        </details>
      )}
      <div aria-live="polite">
        {turns.slice(-1).map(({ message, answer }) => (
          <div key={turns.length}>
            <div className="bubble">{message}</div>
            <p>{answer.reply}</p>
            {answer.source === 'fallback' && (
              <small>Local AI unavailable. Used your words directly.</small>
            )}
          </div>
        ))}
        {error && <p role="alert">{error}</p>}
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault()
          void send(text)
        }}
      >
        <div className="input">
          <input
            aria-label="Message Sonar"
            maxLength={240}
            value={text}
            readOnly={busy}
            onChange={(e) => setText(e.target.value)}
            placeholder={
              context
                ? 'Try “make it calmer” or “why #2?”'
                : 'Find me some rainy day jazz…'
            }
          />
          <button aria-label="Send message" disabled={!text.trim() || busy}>
            {busy ? <LoaderCircle className="spin" /> : <ArrowUp />}
          </button>
        </div>
      </form>
      <div className="prompts">
        {busy ? (
          <p role="status">Searching locally…</p>
        ) : (
          (context
            ? ['More like #1', 'Why #1?', 'Show more']
            : ['Rainy day jazz', 'Upbeat indie rock', 'Quiet piano']
          ).map((label) => (
            <button key={label} onClick={() => send(label)}>
              {label}
            </button>
          ))
        )}
      </div>
      {latest?.context && (
        <Tracks
          data={{
            mode: 'hybrid',
            query: latest.context.query,
            results: latest.results,
          }}
        />
      )}
    </section>
  )
}
