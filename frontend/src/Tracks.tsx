import { Clock3, Sparkles, Tags } from 'lucide-react'
import type { Results } from './api'

export function Tracks({ data }: { data: Results }) {
  if (!data.results.length)
    return (
      <section className="message">
        <h2>No matching tracks</h2>
        <p>Try fewer words or use vector search to explore similar sounds.</p>
      </section>
    )
  return (
    <section className="results">
      <div className="summary">
        <h2>Matches for “{data.query}”</h2>
        <span>
          {data.mode} · {data.results.length} tracks
        </span>
      </div>
      {data.results.map((t, i) => {
        const model = t.explanation_source === 'model'
        const tags = t.cited_tags ?? t.tags.slice(0, 4)
        const hue = (t.source_id * 137) % 360
        return (
          <article key={t.id}>
            <span className="rank">{String(i + 1).padStart(2, '0')}</span>
            <div
              aria-hidden="true"
              className="cover"
              style={{
                background:
                  'linear-gradient(' +
                  hue +
                  'deg,hsl(' +
                  hue +
                  ' 67% 32%),hsl(' +
                  (hue + 60) +
                  ' 90% 74%))',
              }}
            >
              <i style={{ transform: 'rotate(' + hue + 'deg)' }} />
            </div>
            <div className="meta">
              <h3>{t.title}</h3>
              <p>
                {t.artist}
                {t.album && <span> · {t.album}</span>}
              </p>
              <div className="tags">
                {t.genre !== 'unknown' && <b>{t.genre}</b>}
                {tags.map((tag, j) => (
                  <span key={j}>{tag}</span>
                ))}
              </div>
            </div>
            <div className="time">
              <Clock3 size={14} />
              {Math.floor(t.duration / 60)}:
              {String(t.duration % 60).padStart(2, '0')}
            </div>
            {t.explanation && (
              <div className="note">
                <strong>
                  {model ? <Sparkles size={14} /> : <Tags size={14} />}
                  {model ? 'AI explanation' : 'Catalog note'}
                </strong>
                {t.explanation}
              </div>
            )}
          </article>
        )
      })}
    </section>
  )
}
