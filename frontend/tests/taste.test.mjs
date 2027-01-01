import { test } from 'node:test'
import assert from 'node:assert/strict'
import { blank, personalize, importHistory } from '../src/taste.ts'

const file = (rows) => ({ size: 100, text: async () => JSON.stringify(rows) })
const event = { artistName: 'Sky', trackName: 'Song', msPlayed: 30000 }
test('merge formats and skip short, private and spoken content', async () => {
  const result = await importHistory([
    file([
      event,
      { ...event, msPlayed: 29999 },
      { ...event, incognito_mode: true },
      { ...event, episodeName: 'Talk' },
    ]),
    file([
      {
        master_metadata_album_artist_name: ' SKY ',
        master_metadata_track_name: 'Private title',
        ms_played: 45000,
        ip_addr: 'ignored',
      },
    ]),
  ])
  assert.deepEqual(result, [{ name: 'Sky', plays: 2 }])
})
test('reject bad files and empty imports', async () => {
  for (const bad of [
    file([]),
    file({}),
    { size: 1, text: async () => '{bad' },
    file([{ ...event, msPlayed: '50000' }]),
  ])
    await assert.rejects(importHistory([bad]))
})
test('bound profile size and sort most played first', async () => {
  const result = await importHistory([
    file([
      ...Array.from({ length: 60 }, (_, i) => ({
        ...event,
        artistName: String(i),
      })),
      event,
      event,
    ]),
  ])
  assert.equal(result.length, 50)
  assert.deepEqual(result[0], { name: 'Sky', plays: 2 })
})
const songs = Array.from({ length: 12 }, (_, i) => ({
  artist: 'Artist ' + i,
  genre: 'Pop',
  cues: i === 2 ? ['quiet', 'piano'] : [],
}))
const order = (taste) => personalize(songs, taste).map((r) => r.original)
test('blank and disabled profiles preserve model order', () => {
  for (const profile of [
    blank,
    { ...blank, enabled: false, favorites: ['Artist 1'], styles: ['Piano'] },
  ])
    assert.deepEqual(
      order(profile),
      songs.map((_, i) => i),
    )
})
test('style and history change relevant positions', () => {
  assert.equal(order({ ...blank, styles: ['Piano', 'Quiet'] })[0], 2)
  assert.equal(
    order({ ...blank, history: [{ name: 'Artist 2', plays: 40 }] })[0],
    2,
  )
})
test('collaborators match exactly and partial names do not', () => {
  const ranked = personalize(
    [
      { artist: 'Skylar', genre: '' },
      { artist: 'Band & Sky', genre: '' },
    ],
    { ...blank, favorites: ['Sky'] },
  )
  assert.deepEqual(
    ranked.map((t) => t.reasons),
    [['Favorite artist'], []],
  )
})
test('all candidates preserved and preference movement bounded', () => {
  const ranked = order({
    ...blank,
    history: [{ name: 'Artist 11', plays: 100 }],
    favorites: ['Artist 11'],
    styles: ['Pop'],
  })
  assert.equal(new Set(ranked).size, 12)
  assert.ok(ranked.indexOf(11) >= 5)
})
