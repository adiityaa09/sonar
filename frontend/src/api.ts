export type Mode = 'audio' | 'hybrid' | 'vector' | 'keyword'
export type Options = { q: string; mode: Mode; explain: boolean }
export type Track = {
  id: number
  source_id: number
  title: string
  artist: string
  album: string | null
  duration: number
  genre: string
  tags: string[]
  score: number
  explanation?: string
  explanation_source?: 'model' | 'fallback'
  cited_genre?: string
  cited_tags?: string[]
}
export type Results = { query: string; mode: Mode; results: Track[] }

export const api = 'http://127.0.0.1:8000'

export async function search(
  { q, mode, explain }: Options,
  signal: AbortSignal,
): Promise<Results> {
  const params = new URLSearchParams({
    q,
    mode,
    explain: String(explain),
    k: '10',
  })
  const response = await fetch(api + '/search?' + params, { signal })
  if (response.status === 429) {
    const wait = response.headers.get('retry-after') || '60'
    throw new Error(
      'Try again in ' + wait + ' seconds, or turn off explanations.',
    )
  }
  if (response.status === 503 && mode === 'audio')
    throw new Error('Audio ranking is unavailable. Try Hybrid or check the local audio model.')
  if (response.status === 503)
    throw new Error(
      'Search is unavailable. Check the catalog and local model, then retry.',
    )
  if (!response.ok)
    throw new Error('Search failed. Check your search terms and try again.')
  return response.json()
}
