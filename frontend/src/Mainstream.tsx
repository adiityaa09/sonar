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

const names = new Intl.DisplayNames(['en'], { type: 'region' })
const markets =
  'IN US GB CA AU FR DE IT ES MX BR JP KR TW HK ID PH TH VN TR ZA NG EG AE SA PL NL SE CO AR UA PT IL MY NZ SG CL PE GR KE IE AT CH BE DK FI NO CZ HU RO LK GH JM MA CN'
    .split(' ')
    .sort((a, b) => names.of(a)!.localeCompare(names.of(b)!))

export function Mainstream({ lyrics }: { lyrics: boolean }) {
  const [notice, setNotice] = useState('')
  const [query, setQuery] = useState('')
  const [country, setCountry] = useState(lyrics ? 'auto' : 'IN')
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
      setNotice('')
      const response = lyrics
        ? await fetch(api + '/identify', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ words: q, region }),
            signal: request.signal,
          })
        : await fetch(
            api + '/mainstream?' + new URLSearchParams({ q, country: region }),
            { signal: request.signal },
          )
      if (response.status === 429)
        throw new Error(
          'Please try again in ' +
            (response.headers.get('retry-after') || '60') +
            ' seconds.',
        )
      if (response.status === 422)
        throw new Error('Try a longer line with more distinctive words.')
      if (!response.ok)
        throw new Error('Apple search is unavailable. Try again shortly.')
      const rows = await response.json()
      if (!request.signal.aborted) {
        setSongs(lyrics ? rows.songs : rows)
        if (lyrics)
          setNotice(
            'Searched ' +
              rows.searched
                .map((code: string) => names.of(code))
                .join(' and ') +
              (rows.partial ? '. Another store was unavailable.' : '.'),
          )
      }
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
            aria-label={lyrics ? 'Lyrics' : 'Song or artist'}
            maxLength={lyrics ? 300 : 120}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={
              lyrics ? 'Type or paste a lyric…' : 'Search songs or artists…'
            }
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
            {lyrics ? (
              <>
                <option value="auto">Auto region</option>
                {markets.map((code) => (
                  <option key={code} value={code}>
                    {names.of(code)}
                  </option>
                ))}
              </>
            ) : (
              <>
                <option value="IN">India</option>
                <option value="US">United States</option>
              </>
            )}
          </select>
          <button className="go" disabled={!query.trim() || busy}>
            {lyrics ? 'Find song' : 'Search'} <ArrowRight size={18} />
          </button>
        </div>
      </form>
      <p className="privacy">
        Searches go to Apple’s music catalog.{' '}
        {lyrics
          ? 'Matches are estimates. Coverage varies by language and region.'
          : 'No sign-in needed.'}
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
          {lyrics ? 'Clear search' : '← Browse artists'}
        </button>
      )}
      {!lyrics &&
        !term &&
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
        {term && notice && <p>{notice}</p>}
        {busy ? (
          <p role="status">
            <LoaderCircle className="spin" /> Searching…
          </p>
        ) : error ? (
          <p role="alert">{error}</p>
        ) : term && !songs.length ? (
          <p>No matches. Try another line, spelling or region.</p>
        ) : (
          songs.length > 0 && (
            <>
              <div className="summary">
                <h2>
                  {lyrics ? 'Possible matches' : 'Matches for “' + term + '”'}
                </h2>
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
