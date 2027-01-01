import { useState } from 'react'
import { createRoot } from 'react-dom/client'
import { AudioLines, Search, TextSearch } from 'lucide-react'
import { Mainstream } from './Mainstream'
import '@fontsource-variable/dm-sans'
import '@fontsource/instrument-serif/latin-400-italic.css'
import './style.css'

function App() {
  const [lyrics, setLyrics] = useState(true)
  const [home, setHome] = useState(0)
  return (
    <div className="active">
      <header>
        <button
          className="logo"
          aria-label="Sonar home"
          onClick={() => {
            setLyrics(true)
            setHome((n) => n + 1)
          }}
        >
          <AudioLines size={35} strokeWidth={2.6} /> Sonar
        </button>
      </header>
      <main>
        <section className="hero">
          <h1>
            {lyrics ? (
              <>
                What’s that <em>song?</em>
              </>
            ) : (
              <>
                Find your <em>favorites.</em>
              </>
            )}
          </h1>
          {lyrics && (
            <p>
              Type a line you remember. Try six to twelve distinctive words.
            </p>
          )}
        </section>
        <div className="switcher">
          <button aria-pressed={lyrics} onClick={() => setLyrics(true)}>
            <TextSearch size={16} /> Lyrics
          </button>
          <button aria-pressed={!lyrics} onClick={() => setLyrics(false)}>
            <Search size={16} /> Song or artist
          </button>
        </div>
        <Mainstream key={String(lyrics) + home} lyrics={lyrics} />
      </main>
    </div>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
