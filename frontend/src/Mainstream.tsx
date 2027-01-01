import { useEffect, useRef, useState } from 'react'
import { ArrowRight, ArrowUpRight, LoaderCircle, Search } from 'lucide-react'
import { api } from './api'
import { TastePanel } from './TastePanel'
import { blank, loadTaste, personalize, storageKey, type Taste } from './taste'

type Song = {
  id: number
  title: string
  artist: string
  genre: string
  cues?: string[]
  catalog_rank?: number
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

export function Mainstream({
  lyrics,
  discover,
}: {
  lyrics: boolean
  discover: boolean
}) {
  const [taste, setTaste] = useState(loadTaste)
  const [warning, setWarning] = useState(false)
  function changeTaste(next: Taste) {
    if (next === blank || (taste.history.length && !next.history.length))
      setArtist('')
    setTaste(next)
    setBaseline(false)
    try {
      if (next === blank) localStorage.removeItem(storageKey)
      else localStorage.setItem(storageKey, JSON.stringify(next))
      setWarning(false)
    } catch {
      setWarning(true)
    }
  }
  const [fuzzy, setFuzzy] = useState(true)
  const [artist, setArtist] = useState('')
  const [trained, setTrained] = useState(false)
  const [baseline, setBaseline] = useState(false)
  const [notice, setNotice] = useState('')
  const [query, setQuery] = useState('')
  const [country, setCountry] = useState(lyrics ? 'auto' : 'IN')
  const [songs, setSongs] = useState<Song[]>([])
  const [term, setTerm] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const personalized =
    discover &&
    trained &&
    taste.enabled &&
    !baseline &&
    !!(taste.history.length || taste.favorites.length || taste.styles.length)
  const ranked = personalize(
    baseline
      ? [...songs].sort((a, b) => a.catalog_rank! - b.catalog_rank!)
      : songs,
    personalized ? taste : blank,
  )
  const active = useRef<AbortController | null>(null)
  useEffect(() => () => active.current?.abort(), [])

  async function find(value: string, region = country, expand = fuzzy) {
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
      setBaseline(false)
      setTrained(false)
      const response = discover
        ? await fetch(api + '/discover', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: q, country: region, artist }),
            signal: request.signal,
          })
        : lyrics
          ? await fetch(api + '/identify', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ words: q, region, fuzzy: expand }),
              signal: request.signal,
            })
          : await fetch(
              api +
                '/mainstream?' +
                new URLSearchParams({ q, country: region }),
              { signal: request.signal },
            )
      if (response.status === 429)
        throw new Error(
          'Please try again in ' +
            (response.headers.get('retry-after') || '60') +
            ' seconds.',
        )
      if (response.status === 422)
        throw new Error(
          lyrics
            ? 'Try a longer line with more distinctive words.'
            : 'Check your search and try again.',
        )
      if (!response.ok)
        throw new Error('Apple search is unavailable. Try again shortly.')
      const rows = await response.json()
      if (!request.signal.aborted) {
        setSongs(lyrics || discover ? rows.songs : rows)
        if (discover) {
          setTrained(rows.ranking === 'minilm-v1')
          setNotice(
            (rows.ranking === 'minilm-v1'
              ? 'Ranked by Sonar MiniLM v1'
              : rows.ranking === 'catalog'
                ? 'Model unavailable. Showing catalog order'
                : 'No candidates') +
              ' · ' +
              rows.sources.join(' + ') +
              (rows.partial ? ' · Partial catalog results' : ''),
          )
        }
        if (lyrics)
          setNotice(
            'Searched ' +
              rows.searched
                .map((code: string) => names.of(code))
                .join(' and ') +
              '. ' +
              (rows.methods.length > 1
                ? 'Also tried ' +
                  rows.methods
                    .slice(1)
                    .map((method: string) =>
                      method === 'opening'
                        ? 'opening words'
                        : method === 'ending'
                          ? 'ending words'
                          : method === 'spelling'
                            ? 'spelling variants'
                            : method === 'punctuation'
                              ? 'simplified punctuation'
                              : 'alternate script',
                    )
                    .join(', ') +
                  '. '
                : '') +
              (rows.partial ? 'Some lookups were unavailable.' : ''),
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
      {discover && (
        <TastePanel
          taste={taste}
          update={changeTaste}
          warning={warning}
          choose={(value) => {
            setArtist(value)
            document
              .querySelector<HTMLDetailsElement>('.taste')
              ?.removeAttribute('open')
          }}
        />
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault()
          void find(query)
        }}
      >
        <div className="input">
          <Search size={22} />
          <input
            aria-label={
              discover
                ? 'Describe the music'
                : lyrics
                  ? 'Lyrics'
                  : 'Song or artist'
            }
            maxLength={discover ? 240 : lyrics ? 300 : 120}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={
              discover
                ? 'Sad Hindi songs for a late-night drive…'
                : lyrics
                  ? 'Type or paste a lyric…'
                  : 'Search songs or artists…'
            }
          />
        </div>
        {lyrics && (
          <label className="fuzzy">
            <input
              type="checkbox"
              checked={fuzzy}
              disabled={busy}
              onChange={(e) => {
                setFuzzy(e.target.checked)
                if (term && query.trim() === term)
                  void find(term, country, e.target.checked)
                else if (term) {
                  setTerm('')
                  setSongs([])
                  setError('')
                }
              }}
            />{' '}
            Try spelling variants and shorter phrases
          </label>
        )}
        {discover && (
          <div className="input artist-filter">
            <input
              value={artist}
              maxLength={100}
              aria-label="Limit to artist"
              placeholder="Limit to an artist (optional)"
              onChange={(e) => setArtist(e.target.value)}
            />
          </div>
        )}
        <div className="tools">
          <select
            aria-label="Apple storefront"
            value={country}
            onChange={(e) => {
              setCountry(e.target.value)
              if (!discover && term && query.trim() === term)
                void find(term, e.target.value)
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
            {discover ? 'Discover' : lyrics ? 'Find song' : 'Search'}{' '}
            <ArrowRight size={18} />
          </button>
        </div>
      </form>
      <p className="privacy">
        Searches go to Apple’s music catalog.{' '}
        {lyrics
          ? 'Matches are estimates. Alternate phrases may also be sent when enabled.'
          : discover
            ? 'Mood tags are editorial. Ranking uses song metadata.'
            : 'No sign-in needed.'}
      </p>
      {term && (
        <button
          className="back"
          onClick={() => {
            active.current?.abort()
            setTerm('')
            setArtist('')
            setQuery('')
            setBusy(false)
            setError('')
            setSongs([])
          }}
        >
          {lyrics || discover ? 'Clear search' : '← Browse artists'}
        </button>
      )}
      {discover && !term && (
        <div className="prompts">
          {[
            'Sad Hindi songs for a late night drive',
            'Punjabi dance party',
            'Quiet piano after a breakup',
            'Synth pop for night driving',
          ].map((q) => (
            <button key={q} onClick={() => find(q)}>
              {q}
            </button>
          ))}
        </div>
      )}
      {!discover &&
        !lyrics &&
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
        {term && notice && (
          <p>{baseline ? 'Catalog order · Same candidates' : notice}</p>
        )}
        {personalized && (
          <p className="taste-summary">
            {ranked.some((item) => item.reasons.length)
              ? 'Personalized with My taste'
              : 'No preference matches here. Showing MiniLM order.'}
          </p>
        )}
        {trained && term && (
          <button
            className="compare"
            aria-pressed={baseline}
            onClick={() => setBaseline(!baseline)}
          >
            {baseline ? 'Show Sonar ranking' : 'Compare catalog order'}
          </button>
        )}
        {busy ? (
          <p role="status">
            <LoaderCircle className="spin" />{' '}
            {discover
              ? 'Looking up songs and ranking them on this device…'
              : 'Searching…'}
          </p>
        ) : error ? (
          <p role="alert">{error}</p>
        ) : term && !songs.length ? (
          <p>No matches. Try different words or another region.</p>
        ) : (
          songs.length > 0 && (
            <>
              <div className="summary">
                <h2>
                  {lyrics ? 'Possible matches' : 'Matches for “' + term + '”'}
                </h2>
                <span>{songs.length} songs</span>
              </div>
              {ranked.map(({ song: s, reasons, original }, i) => (
                <article key={s.id}>
                  <span className="rank">{String(i + 1).padStart(2, '0')}</span>
                  <div className="meta">
                    <h3>{s.title}</h3>
                    {!!reasons.length && (
                      <p className="taste-reason">
                        {reasons.join(' · ')}
                        {original > i ? ' · Up ' + (original - i) : ''}
                      </p>
                    )}
                    {discover && (
                      <div className="tags">
                        {s.genre && <b>{s.genre}</b>}
                        {s.cues?.map((t) => (
                          <span key={t}>{t}</span>
                        ))}
                      </div>
                    )}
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
