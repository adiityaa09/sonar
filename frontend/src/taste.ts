export type ArtistCount = { name: string; plays: number }
export type Taste = {
  enabled: boolean
  favorites: string[]
  styles: string[]
  history: ArtistCount[]
}
export const blank: Taste = {
  enabled: true,
  favorites: [],
  styles: [],
  history: [],
}
export const key = (s: string) =>
  s.normalize('NFKC').trim().replace(/\s+/g, ' ').toLowerCase()

export function parseHistory(rows: unknown, counts: Map<string, ArtistCount>) {
  if (!Array.isArray(rows))
    throw new Error('Choose Spotify streaming history JSON files.')
  for (const row of rows) {
    if (
      !row ||
      typeof row !== 'object' ||
      row.incognito_mode === true ||
      row.episodeName ||
      row.episode_name
    )
      continue
    const artist = row.master_metadata_album_artist_name ?? row.artistName
    const track = row.master_metadata_track_name ?? row.trackName
    const duration = row.ms_played ?? row.msPlayed
    if (
      typeof artist !== 'string' ||
      !artist.trim() ||
      artist.length > 100 ||
      typeof track !== 'string' ||
      !track.trim() ||
      !Number.isFinite(duration) ||
      duration < 30000
    )
      continue
    const id = key(artist)
    const current = counts.get(id)
    if (current) current.plays++
    else counts.set(id, { name: artist.trim(), plays: 1 })
  }
}

export async function importHistory(files: Pick<File, 'text' | 'size'>[]) {
  if (files.length > 40 || files.some((f) => f.size > 64 * 1024 * 1024))
    throw new Error('Select up to 40 JSON files under 64 MB each.')
  const counts = new Map<string, ArtistCount>()
  for (const file of files) {
    let rows: unknown
    try {
      rows = JSON.parse((await file.text()).replace(/^\uFEFF/, ''))
    } catch {
      throw new Error(
        'Could not read this JSON. Extract the Spotify export first.',
      )
    }
    parseHistory(rows, counts)
  }
  if (!counts.size)
    throw new Error(
      'No music plays of at least 30 seconds found. Check your streaming history files.',
    )
  return [...counts.values()]
    .sort((a, b) => b.plays - a.plays || a.name.localeCompare(b.name))
    .slice(0, 50)
}

export const storageKey = 'sonar.taste.v1'
export function loadTaste(): Taste {
  try {
    const p = JSON.parse(localStorage.getItem(storageKey) ?? 'null')
    if (
      p &&
      typeof p.enabled === 'boolean' &&
      [p.favorites, p.styles].every(
        (a) =>
          Array.isArray(a) &&
          a.length <= 30 &&
          a.every((x) => typeof x === 'string' && x.length <= 100),
      ) &&
      Array.isArray(p.history) &&
      p.history.length <= 50 &&
      p.history.every(
        (h: ArtistCount) =>
          typeof h.name === 'string' &&
          h.name.length <= 100 &&
          Number.isSafeInteger(h.plays) &&
          h.plays > 0,
      )
    )
      return p
  } catch {
    /* Storage may be unavailable in private browsing. */
  }
  return blank
}

type Candidate = { artist: string; genre: string; cues?: string[] }
export function personalize<T extends Candidate>(songs: T[], taste: Taste) {
  const counts = new Map(taste.history.map((h) => [key(h.name), h.plays]))
  const peak = Math.max(1, ...counts.values())
  const favorites = new Set(taste.favorites.map(key))
  return songs
    .map((song, index) => {
      const reasons: string[] = []
      let boost = 0
      if (taste.enabled) {
        const artist = key(song.artist)
        const credits = [
          artist,
          ...artist.split(/\s+(?:&|feat\.?|ft\.?|x)\s+|,\s+/),
        ]
        if (credits.some((c) => favorites.has(c))) {
          boost += 3.5
          reasons.push('Favorite artist')
        }
        const plays = Math.max(...credits.map((c) => counts.get(c) ?? 0))
        if (plays) {
          boost += (3 * Math.log1p(plays)) / Math.log1p(peak)
          reasons.push(
            plays === 1 ? '1 imported play' : plays + ' imported plays',
          )
        }
        const labels = [song.genre, ...(song.cues ?? [])].map(key)
        const matches = taste.styles.filter((s) => labels.includes(key(s)))
        if (matches.length) {
          boost += Math.min(3, 2 * matches.length)
          reasons.push(...matches)
        }
      }
      return {
        song,
        reasons,
        position: index - Math.min(6, boost),
        original: index,
      }
    })
    .sort((a, b) => a.position - b.position || a.original - b.original)
}
