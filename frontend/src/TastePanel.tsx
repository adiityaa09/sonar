import { useState } from 'react'
import { SlidersHorizontal, X } from 'lucide-react'
import { blank, importHistory, key, type Taste } from './taste'

const styles = [
  'Bollywood',
  'Punjabi',
  'Pop',
  'Rock',
  'Hip-Hop/Rap',
  'Jazz',
  'Dance',
  'Piano',
  'Romantic',
  'Electronic',
  'Acoustic',
  'Workout',
  'Sad',
  'Chill',
]

export function TastePanel({
  taste,
  update,
  choose,
  warning,
}: {
  taste: Taste
  update: (t: Taste) => void
  choose: (artist: string) => void
  warning: boolean
}) {
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [status, setStatus] = useState('')
  const [confirm, setConfirm] = useState(false)
  function favorite(value: string) {
    const artist = value.trim()
    if (!artist) return
    if (taste.favorites.some((a) => key(a) === key(artist))) {
      setStatus('Already a favorite.')
      return
    }
    if (taste.favorites.length >= 30) {
      setStatus('Remove a favorite before adding another.')
      return
    }
    update({ ...taste, favorites: [...taste.favorites, artist] })
    setName('')
    setStatus('')
  }
  async function read(files: File[]) {
    if (!files.length) return
    setBusy(true)
    setStatus('Reading locally…')
    try {
      const history = await importHistory(files)
      update({ ...taste, history })
      setStatus('Imported ' + history.length + ' top artists.')
    } catch (e) {
      setStatus(e instanceof Error ? e.message : 'Import failed.')
    } finally {
      setBusy(false)
    }
  }
  return (
    <details className="taste">
      <summary>
        <SlidersHorizontal size={17} /> My taste{' '}
        <small>
          {!taste.enabled
            ? 'Off'
            : taste.history.length ||
                taste.favorites.length ||
                taste.styles.length
              ? 'On'
              : 'Set up'}
        </small>
      </summary>
      <fieldset disabled={busy}>
        <label className="toggle">
          <input
            type="checkbox"
            checked={taste.enabled}
            onChange={() => update({ ...taste, enabled: !taste.enabled })}
          />
          Personalize Discover results
        </label>
        <p>
          Saved in this browser. Anyone using this browser profile can see your
          preferences.
        </p>
        {warning && (
          <p role="alert">
            Browser storage unavailable. Changes may not persist.
          </p>
        )}
        <h3>Favorite artists</h3>
        <div className="add-artist">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            aria-label="Favorite artist"
            maxLength={100}
            placeholder="Add an artist"
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.nativeEvent.isComposing) {
                e.preventDefault()
                favorite(name)
              }
            }}
          />
          <button disabled={!name.trim()} onClick={() => favorite(name)}>
            Add
          </button>
        </div>
        {taste.favorites.length > 0 && (
          <p>
            Choose a favorite to fill the artist filter. Only a submitted search
            sends the artist to Apple.
          </p>
        )}
        <div className="prompts">
          {taste.favorites.map((a) => (
            <span className="favorite-pair" key={a}>
              <button onClick={() => choose(a)} aria-label={'Limit to ' + a}>
                {a}
              </button>
              <button
                aria-label={'Remove ' + a}
                onClick={() =>
                  update({
                    ...taste,
                    favorites: taste.favorites.filter((f) => f !== a),
                  })
                }
              >
                <X size={14} />
              </button>
            </span>
          ))}
        </div>
        <h3>Genres and moods</h3>
        <div className="prompts">
          {styles.map((s) => (
            <button
              key={s}
              aria-pressed={taste.styles.includes(s)}
              onClick={() =>
                update({
                  ...taste,
                  styles: taste.styles.includes(s)
                    ? taste.styles.filter((v) => v !== s)
                    : [...taste.styles, s],
                })
              }
            >
              {s}
            </button>
          ))}
        </div>
        <h3>Spotify listening history</h3>
        <p>
          Choose extracted streaming history JSON files together. Import
          replaces previous counts. Only your top 50 artists and play counts
          stay in this browser. Plays under 30 seconds are skipped.
        </p>
        <input
          type="file"
          multiple
          accept=".json,application/json"
          aria-label="Spotify history"
          onChange={(e) => {
            const files = Array.from(e.target.files ?? [])
            e.target.value = ''
            void read(files)
          }}
        />
        <p role="status">{status}</p>
        {!!taste.history.length && (
          <>
            <h3>Most played</h3>
            <p>
              Select an artist to fill the artist filter. Searching sends that
              artist to Apple.
            </p>
            <div className="prompts">
              {taste.history.slice(0, 10).map((h) => (
                <button key={h.name} onClick={() => choose(h.name)}>
                  {h.name} · {h.plays}
                </button>
              ))}
            </div>
            <button
              onClick={() => {
                update({ ...taste, history: [] })
                setStatus('History removed.')
              }}
            >
              Remove history
            </button>
          </>
        )}
        {confirm ? (
          <div className="prompts">
            <button
              onClick={() => {
                update(blank)
                setConfirm(false)
                setStatus('Preferences cleared.')
                setName('')
              }}
            >
              Confirm reset
            </button>
            <button onClick={() => setConfirm(false)}>Cancel</button>
          </div>
        ) : (
          <button onClick={() => setConfirm(true)}>Reset my taste</button>
        )}
      </fieldset>
    </details>
  )
}
