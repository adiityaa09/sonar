import { useState } from 'react'
import { createRoot } from 'react-dom/client'
import { AudioLines, Search, TextSearch } from 'lucide-react'
import { Mainstream } from './Mainstream'
import '@fontsource-variable/dm-sans'
import '@fontsource/instrument-serif/latin-400-italic.css'
import './style.css'

function App() {
  const [tab, setTab] = useState<'lyrics' | 'artist' | 'discover'>('lyrics')
  const lyrics = tab === 'lyrics'
  const discover = tab === 'discover'
  const [home, setHome] = useState(0)
  return (
    <div className="active">
      <header>
        <button
          className="logo"
          aria-label="Sonar home"
          onClick={() => {
            setTab('lyrics')
            setHome((n) => n + 1)
          }}
        >
          <AudioLines size={35} strokeWidth={2.6} /> Sonar
        </button>
      </header>
      <main>
        <section className="hero">
          <h1>
            {discover ? (
              <>
                Find your <em>sound.</em>
              </>
            ) : lyrics ? (
              <>
                What’s that <em>song?</em>
              </>
            ) : (
              <>
                Find your <em>favorites.</em>
              </>
            )}
          </h1>
          {discover && (
            <p>
              Describe the moment. Sonar ranks songs with your fine-tuned model.
            </p>
          )}
          {lyrics && (
            <p>
              Type a line you remember. Try six to twelve distinctive words.
            </p>
          )}
        </section>
        <div className="switcher">
          <button aria-pressed={lyrics} onClick={() => setTab('lyrics')}>
            <TextSearch size={16} /> Lyrics
          </button>
          <button
            aria-pressed={tab === 'artist'}
            onClick={() => setTab('artist')}
          >
            <Search size={16} /> Song or artist
          </button>
          <button aria-pressed={discover} onClick={() => setTab('discover')}>
            Discover
          </button>
        </div>
        <Mainstream key={tab + home} lyrics={lyrics} discover={discover} />
      </main>
    </div>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
