// Read-only App Store Connect exports. Reuse the local TestFlight signing config.
import { sign } from 'node:crypto'
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'
import { gunzipSync } from 'node:zlib'

process.umask(0o077)
const home = homedir()
const config = join(home, '.config/trinket')
const { key_id: kid, issuer_id: iss, key_filepath } = JSON.parse(readFileSync(join(config, 'testflight.json')))
const key = readFileSync(key_filepath.replace(/^~\//, home + '/'))
const vendor = readFileSync(join(config, 'sales-vendor-number'), 'utf8').trim()
const root = join(home, '.local/share/trinket/launch-reporting')
mkdirSync(root, { recursive: true })
const output = mkdtempSync(join(root, 'apple-'))
const reports = new Map([
  ['App Downloads Standard', 3], ['App Downloads Detailed', 4],
  ['App Store Installation and Deletion Standard', 5], ['App Store Installation and Deletion Detailed', 6],
  ['App Sessions Standard', 7], ['App Sessions Detailed', 8],
  ['App Store Purchases Standard', 12], ['App Store Purchases Detailed', 13],
  ['App Store Discovery and Engagement Standard', 14], ['App Store Discovery and Engagement Detailed', 15]
])
const origin = 'https://api.appstoreconnect.apple.com'
const encode = object => Buffer.from(JSON.stringify(object)).toString('base64url')
function authorization() {
  const now = Math.floor(Date.now() / 1000)
  const payload = encode({ alg: 'ES256', kid, typ: 'JWT' }) + '.' +
    encode({ iss, iat: now - 10, exp: now + 480, aud: 'appstoreconnect-v1' })
  return 'Bearer ' + payload + '.' + sign('sha256', Buffer.from(payload),
    { key, dsaEncoding: 'ieee-p1363' }).toString('base64url')
}
async function apple(url, accept = 'application/json') {
  if (new URL(url).origin !== origin) throw Error('Unexpected API origin')
  return fetch(url, { redirect: 'error', headers: { Authorization: authorization(), Accept: accept } })
}
async function all(path) {
  const rows = []
  for (let url = origin + '/v1/' + path; url;) {
    const response = await apple(url)
    if (!response.ok) throw Error('Analytics request failed: ' + response.status)
    const { data, links } = await response.json()
    rows.push(...data)
    url = links?.next
  }
  return rows
}
async function save(response, name) {
  if (!response.ok) throw Error('Export failed: ' + response.status)
  const bytes = Buffer.from(await response.arrayBuffer())
  const data = bytes[0] === 31 && bytes[1] === 139 ? gunzipSync(bytes) : bytes
  if (!data.subarray(0, 512).includes(9)) throw Error('Expected a TSV')
  writeFileSync(join(output, name), data, { flag: 'wx', mode: 0o600 })
}
const ongoing = (await all('apps/6811284921/analyticsReportRequests'))
  .filter(r => r.attributes.accessType === 'ONGOING' && !r.attributes.stoppedDueToInactivity)
if (ongoing.length !== 1) throw Error('Expected one ongoing Analytics request')
const available = await all('analyticsReportRequests/' + ongoing[0].id + '/reports?limit=200')
const dates = Array.from({ length: 8 }, (_, i) => new Date(Date.now() - i * 86400000).toISOString().slice(0, 10))
for (const [name, number] of reports) {
  const report = available.find(r => r.attributes.name === name)
  if (!report) throw Error('Missing report: ' + name)
  const instances = await all('analyticsReports/' + report.id + '/instances?filter[granularity]=DAILY&limit=100')
  const current = instances.filter(i => dates.includes(i.attributes.processingDate))
  if (!current.length) console.error('No recent instances:', name)
  for (const item of current) {
    const segments = await all('analyticsReportInstances/' + item.id + '/segments')
    if (!segments.length) throw Error('Empty segment list for ' + name)
    for (const [index, segment] of segments.entries()) {
      const url = new URL(segment.attributes.url)
      if (url.protocol !== 'https:') throw Error('Unexpected segment protocol')
      // Apple's signed storage URL is separate. Never send it the API credential.
      const response = await fetch(url).catch(() => { throw Error('Segment download failed') })
      await save(response, [number, item.attributes.processingDate, index].join('-') + '.tsv')
    }
  }
}
for (const date of dates.slice(1)) {
  const url = new URL('/v1/salesReports', origin)
  const filters = { reportType: 'SALES', reportSubType: 'SUMMARY', frequency: 'DAILY',
    reportDate: date, vendorNumber: vendor, version: '1_0' }
  for (const [field, value] of Object.entries(filters)) url.searchParams.set('filter[' + field + ']', value)
  const response = await apple(url, 'application/a-gzip')
  if (response.status === 404) console.error('Sales unavailable:', date)
  else await save(response, 'sales' + date + '.tsv')
}
console.log(output)
