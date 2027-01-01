import { useEffect, useRef, useState } from 'react'
import { ArrowRight, ArrowUpRight, LoaderCircle, Search } from 'lucide-react'
import { api } from './api'

type Song = {
  id: number
  title: string
  artist: string
  album: string
  url: string
}
const picks = {
  Bollywood: ['Arijit Singh', 'Shreya Ghoshal', 'Pritam', 'Atif Aslam'],
  Punjabi: ['Diljit Dosanjh', 'AP Dhillon', 'Karan Aujla', 'Sidhu Moose Wala'],
  'Global pop': ['The Weeknd', 'Taylor Swift', 'Bruno Mars', 'Dua Lipa'],
}

export function Mainstream() {
  const [query, setQuery] = useState('')
  const [country, setCountry] = useState('IN')
  const [songs, setSongs] = useState<Song[]>([])
  const [term, setTerm] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const active = useRef<AbortController | null>(null)
  useEffect(() => () => active.current?.abort(), [])

  async function find(value: string, region = country) {
    const q = value.trim()
    if (!q) return
    active.current?.abort()
    const request = new AbortController()
    active.current = request
    setBusy(true)
    setError('')
    setQuery(q)
    setTerm(q)
    setSongs([])
    try {
      const response = await fetch(
        api + '/mainstream?' + new URLSearchParams({ q, country: region }),
        { signal: request.signal },
      )
      if (response.status === 429)
        throw new Error(
          'Please try again in ' +
            (response.headers.get('retry-after') || '60') +
            ' seconds.',
        )
      if (!response.ok)
        throw new Error('Apple search is unavailable. Try again shortly.')
      const rows = await response.json()
      if (!request.signal.aborted) setSongs(rows)
    } catch (e) {
      if (!request.signal.aborted)
        setError(
          e instanceof TypeError
            ? 'Check the Sonar API and your connection.'
            : e instanceof Error
              ? e.message
              : 'Please retry.',
        )
    } finally {
      if (!request.signal.aborted) setBusy(false)
    }
  }

  return (
    <section className="popular">
      <form
        onSubmit={(e) => {
          e.preventDefault()
          void find(query)
        }}
      >
        <div className="input">
          <Search size={22} />
          <input
            aria-label="Song or artist"
            maxLength={120}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search songs or artists…"
          />
        </div>
        <div className="tools">
          <select
            aria-label="Apple storefront"
            value={country}
            onChange={(e) => {
              setCountry(e.target.value)
              if (term && query.trim() === term) void find(term, e.target.value)
              else if (term) {
                active.current?.abort()
                setBusy(false)
                setError('')
                setTerm('')
                setSongs([])
              }
            }}
          >
            <option value="IN">India</option>
            <option value="US">United States</option>
          </select>
          <button className="go" disabled={!query.trim() || busy}>
            Search <ArrowRight size={18} />
          </button>
        </div>
      </form>
      <p className="privacy">
        Searches go to Apple’s music catalog. No sign-in needed.
      </p>
      {term && (
        <button
          className="back"
          onClick={() => {
            active.current?.abort()
            setTerm('')
            setQuery('')
            setBusy(false)
            setError('')
            setSongs([])
          }}
        >
          ← Browse artists
        </button>
      )}
      {!term &&
        Object.entries(picks).map(([label, names]) => (
          <section className="picks" key={label}>
            <h2>{label}</h2>
            <div className="prompts">
              {names.map((name) => (
                <button key={name} onClick={() => find(name)}>
                  {name}
                </button>
              ))}
            </div>
          </section>
        ))}
      <div aria-live="polite">
        {busy ? (
          <p role="status">
            <LoaderCircle className="spin" /> Searching…
          </p>
        ) : error ? (
          <p role="alert">{error}</p>
        ) : term && !songs.length ? (
          <p>No matches. Try another spelling or storefront.</p>
        ) : (
          songs.length > 0 && (
            <>
              <div className="summary">
                <h2>Matches for “{term}”</h2>
                <span>{songs.length} songs</span>
              </div>
              {songs.map((s, i) => (
                <article key={s.id}>
                  <span className="rank">{String(i + 1).padStart(2, '0')}</span>
                  <div className="meta">
                    <h3>{s.title}</h3>
                    <p>
                      {s.artist}
                      {s.album && <span> · {s.album}</span>}
                    </p>
                  </div>
                  <div className="listen">
                    <a target="_blank" rel="noopener noreferrer" href={s.url}>
                      Apple Music <ArrowUpRight size={14} />
                    </a>
                    <a
                      target="_blank"
                      rel="noopener noreferrer"
                      href={
                        'https://open.spotify.com/search/' +
                        encodeURIComponent(s.title + ' ' + s.artist)
                      }
                    >
                      Spotify search <ArrowUpRight size={14} />
                    </a>
                  </div>
                </article>
              ))}
            </>
          )
        )}
      </div>
    </section>
  )
}
