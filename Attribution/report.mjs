import { get, list } from '@vercel/blob'
import { pathToFileURL } from 'node:url'

// One row per receipt day and signed source. Never turn missing hints into zeros
// for purchases, or attribute the receipt date to the original ad spend cohort.
export function summarize(rows) {
  const totals = new Map()
  for (const { received, network, source, kind, sequence, hint } of rows) {
    const key = [received, network, source, kind].join(',')
    if (!totals.has(key)) totals.set(key, {
      received, network, source, kind, firstReports: 0, laterReports: 0,
      firstUnlockHints: 0, laterUnlockHints: 0, unknownHints: 0
    })
    const group = totals.get(key)
    group[sequence === 0 ? 'firstReports' : 'laterReports']++
    if (hint === 'unlock') group[sequence === 0 ? 'firstUnlockHints' : 'laterUnlockHints']++
    if (hint === 'unknown') group.unknownHints++
  }
  return [...totals.keys()].sort().map(key => totals.get(key))
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const rows = []
  let cursor
  do {
    const page = await list({ prefix: 'postbacks/', limit: 100, cursor })
    for (const blob of page.blobs) {
      const result = await get(blob.pathname, { access: 'private' })
      if (result?.statusCode !== 200) throw new Error('Incomplete batch. Rerun the report.')
      rows.push(await new Response(result.stream).json())
    }
    cursor = page.cursor
  } while (cursor)
  if (!rows.length) console.error('No verified postbacks received. Acquisition and sales are unknown.')
  else console.log(JSON.stringify(summarize(rows), null, 2))
}
