// Synthetic profiles only. No stored history or preferences are read.
import assert from 'node:assert/strict'
import { blank, personalize } from '../src/taste.ts'

const cases = [
  [
    'Sad Hindi songs for a late night drive',
    ['Arijit Singh', 'Shreya Ghoshal'],
  ],
  ['Punjabi dance party', ['Diljit Dosanjh', 'Karan Aujla']],
  ['Quiet piano after a breakup', ['Adele', 'Coldplay']],
  ['Synth pop for night driving', ['The Weeknd', 'Dua Lipa']],
]
const totals = {
  profiles: 0,
  original_top5_credits: 0,
  personalized_top5_credits: 0,
  changed_top5: 0,
  max_promotion: 0,
}
for (const [query, artists] of cases) {
  const response = await fetch('http://127.0.0.1:8000/discover', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query }),
  })
  assert.equal(response.status, 200)
  const { songs, ranking, partial } = await response.json()
  assert.equal(ranking, 'minilm-v1')
  assert.equal(partial, false)
  for (const name of artists) {
    const taste = {
      ...blank,
      history: [{ name, plays: 20 }],
      favorites: [name],
    }
    const ranked = personalize(songs, taste)
    assert.deepEqual(
      personalize(songs, { ...taste, enabled: false }).map((row) => row.song),
      songs,
    )
    assert.deepEqual(
      ranked.map((row) => row.song.id).sort(),
      songs.map((s) => s.id).sort(),
    )
    const credits = (items) =>
      items
        .slice(0, 5)
        .filter((s) => s.artist.toLowerCase().includes(name.toLowerCase()))
        .length
    totals.original_top5_credits += credits(songs)
    totals.personalized_top5_credits += credits(ranked.map((row) => row.song))
    totals.changed_top5 += Number(
      ranked.slice(0, 5).some((r, i) => r.original !== i),
    )
    totals.max_promotion = Math.max(
      totals.max_promotion,
      ...ranked.map((r, i) => r.original - i),
    )
    totals.profiles++
  }
}
console.log(JSON.stringify(totals, null, 2))
