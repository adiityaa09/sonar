import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowRight,
  AudioLines,
  CircleHelp,
  CloudRain,
  Layers,
  LoaderCircle,
  Moon,
  ScanSearch,
  Search,
  Sparkles,
  Sun,
  TextSearch,
  X,
} from 'lucide-react'
import { api, search, type Mode, type Results } from './api'
import { Mainstream } from './Mainstream'
import { Chat } from './Chat'
import { Tracks } from './Tracks'
import { Waves } from './Waves'
import '@fontsource-variable/dm-sans'
import '@fontsource/instrument-serif/latin-400-italic.css'
import './style.css'

const modes = [
  {
    id: 'hybrid',
    name: 'Hybrid',
    icon: Layers,
    detail:
      'Combines exact words and similar meanings, then ranks tracks by their position in both lists.',
  },
  {
    id: 'vector',
    name: 'Vector',
    icon: ScanSearch,
    detail:
      'Finds related meanings in titles, artists, genres and tags. Try describing a feeling.',
  },
  {
    id: 'keyword',
    name: 'Keyword',
    icon: TextSearch,
    detail:
      'Matches words in the catalog. Try an artist name, a quoted phrase or piano OR jazz.',
  },
  {
    id: 'audio',
    name: 'Audio',
    icon: AudioLines,
    detail:
      'Reorders the top 100 text matches using sound features. Experimental, with no playback.',
  },
] as const
const suggestions = [
  { icon: Moon, text: 'Late night drive' },
  { icon: CloudRain, text: 'Rainy day jazz' },
  { icon: Sun, text: 'Sunny indie pop' },
]
type State =
  | { kind: 'start' }
  | { kind: 'loading'; explain: boolean }
  | { kind: 'error'; message: string }
  | { kind: 'results'; data: Results }

function App() {
  const [tab, setTab] = useState<'mainstream' | 'search' | 'chat'>('mainstream')
  const [home, setHome] = useState(0)
  const chatting = tab === 'chat'
  const [q, setQ] = useState('')
  const [mode, setMode] = useState<Mode>('hybrid')
  const [explain, setExplain] = useState(false)
  const [state, setState] = useState<State>({ kind: 'start' })
  const [online, setOnline] = useState<boolean | null>(null)
  const active = useRef<AbortController | null>(null)
  const help = useRef<HTMLDialogElement>(null)
  const input = useRef<HTMLInputElement>(null)
  useEffect(() => {
    const check = () =>
      fetch(api + '/health', { signal: AbortSignal.timeout(5000) })
        .then((r) => setOnline(r.ok))
        .catch(() => setOnline(false))
    void check()
    const id = setInterval(check, 30000)
    return () => {
      clearInterval(id)
      active.current?.abort()
    }
  }, [])
  function reset() {
    setTab('mainstream')
    setHome((n) => n + 1)
    active.current?.abort()
    setQ('')
    setState({ kind: 'start' })
    input.current?.focus()
  }
  async function submit(value: string) {
    if (!value.trim()) {
      input.current?.focus()
      return
    }
    active.current?.abort()
    const controller = new AbortController()
    active.current = controller
    setQ(value)
    setState({ kind: 'loading', explain })
    try {
      const data = await search(
        { q: value.trim(), mode, explain },
        controller.signal,
      )
      if (!controller.signal.aborted) {
        setState({ kind: 'results', data })
        setOnline(true)
      }
    } catch (error) {
      if (controller.signal.aborted) return
      const offline = error instanceof TypeError
      if (offline) setOnline(false)
      setState({
        kind: 'error',
        message: offline
          ? 'Start the Sonar API on port 8000, then try again.'
          : error instanceof Error
            ? error.message
            : 'Please retry.',
      })
    }
  }
  const landing = tab === 'search' && state.kind === 'start'
  return (
    <div className={landing ? 'landing' : 'active'}>
      <header>
        <button className="logo" onClick={reset} aria-label="Sonar home">
          <AudioLines size={35} strokeWidth={2.6} />
          Sonar
        </button>
        <nav>
          <span className={'status ' + (online ? 'ok' : '')}>
            <i />
            {online === null
              ? 'Checking API'
              : online
                ? 'API online'
                : 'API offline'}
          </span>
          <button onClick={() => help.current?.showModal()}>
            <CircleHelp size={16} />
            How it works
          </button>
        </nav>
      </header>
      {landing && <Waves />}
      <main>
        {landing && (
          <section className="hero">
            <h1>
              Find music by <em>feeling.</em>
            </h1>
            <p>
              Describe a mood, a moment, or a sound. Discover tracks that match.
            </p>
          </section>
        )}
        {tab === 'mainstream' && (
          <section className="hero">
            <h1>
              Find your <em>favorites.</em>
            </h1>
          </section>
        )}
        <div className="switcher">
          <button
            aria-pressed={tab === 'mainstream'}
            onClick={() => setTab('mainstream')}
          >
            Mainstream
          </button>
          <button
            aria-pressed={tab === 'search'}
            onClick={() => setTab('search')}
          >
            FMA search
          </button>
          <button aria-pressed={chatting} onClick={() => setTab('chat')}>
            FMA chat
          </button>
        </div>
        <div hidden={tab !== 'mainstream'}>
          <Mainstream key={home} />
        </div>
        <div hidden={!chatting}>
          <Chat />
        </div>
        <div hidden={tab !== 'search'}>
          <form
            onSubmit={(e) => {
              e.preventDefault()
              void submit(q)
            }}
          >
            <div className="input">
              <Search size={24} />
              <input
                aria-label="Search music"
                ref={input}
                placeholder="Describe your ideal sound…"
                maxLength={1000}
                value={q}
                onChange={(e) => setQ(e.target.value)}
              />
              {q && (
                <button type="button" aria-label="Clear search" onClick={reset}>
                  <X size={20} />
                </button>
              )}
            </div>
            <div className="tools">
              <div role="group" aria-label="Search mode" className="modes">
                {modes.map((m) => (
                  <button
                    key={m.id}
                    type="button"
                    title={m.detail}
                    aria-pressed={mode === m.id}
                    onClick={() => setMode(m.id)}
                  >
                    <m.icon size={16} />
                    {m.name}
                  </button>
                ))}
              </div>
              <button
                className="explain"
                type="button"
                role="switch"
                aria-checked={explain}
                onClick={() => setExplain(!explain)}
              >
                <Sparkles size={16} />
                Explain
                <span />
              </button>
              <button
                className="go"
                disabled={!q.trim() || state.kind === 'loading'}
              >
                Search <ArrowRight size={18} />
              </button>
            </div>
          </form>
          {landing && (
            <div className="suggestions">
              <span>Try</span>
              {suggestions.map((s) => (
                <button
                  type="button"
                  key={s.text}
                  onClick={() =>
                    submit(
                      mode === 'keyword'
                        ? s.text.split(' ').join(' OR ')
                        : s.text,
                    )
                  }
                >
                  <s.icon size={15} />
                  {s.text}
                </button>
              ))}
            </div>
          )}
          <div aria-live="polite">
            {state.kind === 'loading' && (
              <section className="message">
                <LoaderCircle className="spin" />
                <h2>Searching the catalog…</h2>
                <p>
                  {state.explain
                    ? 'Generating explanations locally may take a minute.'
                    : 'The first search may take a few seconds.'}
                </p>
                <button onClick={reset}>Cancel</button>
              </section>
            )}
            {state.kind === 'error' && (
              <section className="message">
                <h2>Search unavailable</h2>
                <p>{state.message}</p>
                <button onClick={() => submit(q)}>Try again</button>
              </section>
            )}
            {state.kind === 'results' && <Tracks data={state.data} />}
          </div>
        </div>
      </main>
      <dialog ref={help} aria-labelledby="help-title">
        <button
          className="close"
          aria-label="Close"
          onClick={() => help.current?.close()}
        >
          <X />
        </button>
        <h2 id="help-title">How Sonar works</h2>
        <p>
          Mainstream searches Apple by song or artist. Spotify links open a
          search. FMA search and chat use Free Music Archive metadata. Sonar
          does not provide audio playback.
        </p>
        {modes.map((m) => (
          <section key={m.id}>
            <strong>
              <m.icon size={17} />
              {m.name}
            </strong>
            <p>{m.detail}</p>
          </section>
        ))}
        <strong>
          <Sparkles size={17} />
          Explain
        </strong>
        <p>
          Turn on local AI notes with genre and tag citations. Catalog notes
          appear when the model can’t provide a verified citation.
        </p>
      </dialog>
    </div>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
