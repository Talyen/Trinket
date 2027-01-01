// Private read-only reports. Never log API responses, credentials or signed URLs.
import { gunzipSync } from 'node:zlib'
import { readFileSync, existsSync } from 'node:fs'
import { homedir } from 'node:os'
import { sign } from 'node:crypto'
import { parseArgs } from 'node:util'

const config = homedir() + '/.config/trinket/'
const app = '6811284921'
const asc = 'https://api.appstoreconnect.apple.com/v1/'
const read = file => JSON.parse(readFileSync(config + file, 'utf8'))
class ReportError extends Error {}
function check(ok, reason) {
  if (!ok) throw new ReportError(reason)
}

async function request(url, headers, body) {
  const response = await fetch(url, {
    redirect: 'error', signal: AbortSignal.timeout(20000),
    headers: body ? { ...headers, 'Content-Type': 'application/json' } : headers,
    method: body ? 'POST' : 'GET', body: body && JSON.stringify(body),
  })
  check(response.ok, 'HTTP ' + response.status)
  return response.json()
}

function storeHeaders() {
  const { key_id, issuer_id, key_filepath } = read('testflight.json')
  const now = Math.floor(Date.now() / 1000)
  const encode = value => Buffer.from(JSON.stringify(value)).toString('base64url')
  const data = encode({ alg: 'ES256', kid: key_id, typ: 'JWT' }) + '.' +
    encode({ iss: issuer_id, iat: now - 10, exp: now + 480, aud: 'appstoreconnect-v1' })
  const signature = sign('sha256', Buffer.from(data), {
    key: readFileSync(key_filepath.replace(/^~/, homedir())), dsaEncoding: 'ieee-p1363',
  })
  return { Authorization: 'Bearer ' + data + '.' + signature.toString('base64url') }
}

// Verify URL-based tests against the actual public App Store destinations.
// This checks the supplied links only. Recheck saved ads after platform rewriting.
async function destinations(links) {
  check(links.length, 'Provide the final App Store URL for each test arm')
  const tags = new Set()
  const parsed = links.map(link => {
    const url = new URL(link)
    const q = url.searchParams
    check(url.origin === 'https://apps.apple.com' && !url.username && !url.password &&
      /^\/(?:[a-z]{2}\/)?app\/(?:[^/]+\/)?id6811284921\/?$/.test(url.pathname) && !url.hash,
    'Expected a direct Trinket App Store link')
    check([...q.keys()].every(k => ['pt', 'ct', 'mt', 'ppid'].includes(k) && q.getAll(k).length === 1) &&
      q.get('pt') === '129447770' && q.get('mt') === '8', 'Check provider, media type and extra or repeated parameters')
    const tag = q.get('ct')
    check(/^(?:trinket|tr)-[a-z0-9-]{1,32}$/.test(tag ?? '') && !tags.has(tag),
      'Use a distinct lowercase trinket- or tr- campaign token for each independent test')
    tags.add(tag)
    return [tag, q.get('ppid')]
  })
  let pages = []
  if (parsed.some(([, id]) => id !== null)) {
    const response = await request(asc + 'apps/' + app +
      '/appCustomProductPages?include=appCustomProductPageVersions&limit=200', storeHeaders())
    check(!response.links?.next, 'Incomplete custom page list')
    const approved = new Set(response.included?.filter(v => v.attributes.state === 'APPROVED').map(v => v.id))
    pages = response.data.filter(page => page.attributes.visible &&
      page.relationships.appCustomProductPageVersions.data.some(v => approved.has(v.id)))
  }
  const lines = parsed.map(([tag, id]) => {
    if (id === null) return tag + ' | default page'
    const match = pages.find(p => id && new URL(p.attributes.url).searchParams.get('ppid') === id)
    check(match, 'Missing, hidden or unapproved page for ' + tag)
    return tag + ' | ' + match.attributes.name
  })
  console.log(lines.join('\n'))
  console.log('Link check only. Verify saved destination, territory and measurement route before spending.')
}

async function store(showNames) {
  const headers = storeHeaders()
  const [versions, pages] = await Promise.all([
    request(asc + 'apps/' + app + '/appStoreVersions?limit=2&filter[platform]=IOS', headers),
    request(asc + 'apps/' + app + '/appCustomProductPages?include=appCustomProductPageVersions&limit=200', headers),
  ])
  const states = new Map(pages.included?.map(v => [v.id, v.attributes]))
  const groups = new Map()
  for (const page of pages.data) {
    const versions = page.relationships.appCustomProductPageVersions
    check(!versions.links?.next && versions.data.length === versions.meta.paging.total, 'Partial page history')
    const latest = versions.data.map(v => states.get(v.id)).sort((a, b) => b.version - a.version)[0]
    const key = latest?.state ?? 'unknown'
    if (!groups.has(key)) groups.set(key, [])
    groups.get(key).push(page.attributes.name)
  }
  return [
    versions.data.map(({ attributes: v }) => v.versionString + ' ' + v.appVersionState).join(' | '),
    ...Array.from(groups, ([state, names]) => state + ' ' + names.length + (showNames ? ' | ' + names.join(', ') : '')),
    ...(pages.links?.next ? ['More pages available'] : []),
  ]
}

async function downloads() {
  const headers = storeHeaders()
  async function list(path) {
    const response = await request(asc + path + (path.includes('?') ? '&' : '?') + 'limit=200', headers)
    check(!response.links?.next, 'Partial Apple response')
    return response.data
  }
  const ongoing = (await list('apps/' + app + '/analyticsReportRequests'))
    .find(r => r.attributes.accessType === 'ONGOING' && !r.attributes.stoppedDueToInactivity)
  check(ongoing, 'No active ongoing report')
  const report = (await list('analyticsReportRequests/' + ongoing.id + '/reports'))
    .find(r => r.attributes.name === 'App Downloads Standard')
  check(report, 'Downloads report unavailable')
  const instances = await list('analyticsReports/' + report.id + '/instances?filter[granularity]=DAILY')
  const latest = instances.sort((a, b) => b.attributes.processingDate.localeCompare(a.attributes.processingDate))[0]
  check(latest, 'No daily instance')
  const segments = await list('analyticsReportInstances/' + latest.id + '/segments')
  check(segments.length, 'No report segments')
  const days = new Map()
  for (const { attributes } of segments) {
    // Signed S3 URLs must never receive the App Store Connect authorization header.
    const url = new URL(attributes.url)
    check(url.protocol === 'https:' && url.hostname.endsWith('.amazonaws.com'), 'Unexpected download host')
    const response = await fetch(url, { redirect: 'error', signal: AbortSignal.timeout(30000) })
    check(response.ok, 'Segment HTTP ' + response.status)
    const bytes = Buffer.from(await response.arrayBuffer())
    const data = bytes.readUInt16LE() === 0x8b1f ? gunzipSync(bytes) : bytes
    const [header, ...rows] = data.toString().trimEnd().split(/\r?\n/)
    const columns = header.split('\t')
    const indexes = ['Date', 'Download Type', 'Pre-Order', 'Territory', 'Counts'].map(k => columns.indexOf(k))
    check(!indexes.includes(-1), 'Unexpected download columns')
    for (const row of rows) {
      const cells = row.split('\t')
      const [day, type, preorder, territory, count] = indexes.map(i => cells[i])
      check(cells.length === columns.length && /^\d+$/.test(count), 'Malformed download row')
      if (type !== 'First-time download' || preorder) continue
      if (!days.has(day)) days.set(day, new Map())
      const markets = days.get(day)
      markets.set(territory, (markets.get(territory) ?? 0) + Number(count))
    }
  }
  return ['Processed ' + latest.attributes.processingDate + ' only | first downloads ex preorders, UTC | revisions possible',
    ...Array.from(days, ([day, markets]) => day + ' reported ' +
      [...markets.values()].reduce((a, b) => a + b) + ' | US ' + (markets.get('US') ?? '?') +
      ' | top ' + [...markets].sort((a, b) => b[1] - a[1]).slice(0, 5).map(pair => pair.join(' ')).join(', '))]
}

const networks = ['apple', 'google', 'meta', 'reddit', 'tiktok']
function settings(name) {
  const file = 'marketing.json'
  const local = existsSync(config + file) ? read(file)[name] : null
  const get = key => process.env['TRINKET_' + name.toUpperCase() + '_' + key] || local?.[key]
  const required = ['ACCOUNT', 'TOKEN']
  if (name === 'google') required.push('DEVELOPER_TOKEN')
  if (name === 'meta') required.push('VERSION')
  const missing = required.filter(k => !get(k))
  check(!missing.length, 'needs ' + missing.join(', '))
  const id = get('ACCOUNT')
  check(typeof id === 'string' && /^\d+$/.test(id), 'Use a numeric account ID string')
  return { id, get, auth: { Authorization: 'Bearer ' + get('TOKEN') } }
}

const micros = value => value == null ? null : Number(value) / 1e6
const params = values => '?' + new URLSearchParams(values)
async function campaigns(name, start, end, byAd) {
  const { id, get, auth } = settings(name)
  let rows, more, metric = 'clicks'
  if (name === 'google') {
    const headers = { ...auth, 'developer-token': get('DEVELOPER_TOKEN') }
    if (get('MANAGER')) headers['login-customer-id'] = get('MANAGER')
    const query = "SELECT campaign.name, customer.currency_code, metrics.cost_micros, metrics.impressions, metrics.clicks " +
      "FROM campaign WHERE segments.date BETWEEN '" + start + "' AND '" + end + "' ORDER BY metrics.cost_micros DESC"
    const data = await request('https://googleads.googleapis.com/v24/customers/' + id + '/googleAds:search', headers, { query })
    more = data.nextPageToken
    rows = (data.results ?? []).map(({ campaign, metrics, customer }) =>
      [campaign.name, micros(metrics?.costMicros), customer?.currencyCode, metrics?.impressions, metrics?.clicks])
  } else if (name === 'apple') {
    const data = await request('https://api.ads.apple.com/v1/reports/apps/campaigns/query',
      { ...auth, 'X-AP-Context': 'adAccountId=' + id }, {
        pagination: { offset: 0, pageSize: 100 }, sorting: [{ field: 'localSpend', order: 'DESC' }],
        timeRange: { start, end, timeZone: 'ORTZ' }, fields: ['localSpend', 'impressions', 'taps'],
      })
    rows = data.result.rows.map(({ metadata, totalMetrics: m }) =>
      [metadata.name, m?.localSpend?.amount, m?.localSpend?.currency, m?.impressions, m?.taps])
    metric = 'taps'
    more = data.pagination.totalCount > rows.length
  } else if (name === 'meta') {
    const version = get('VERSION')
    check(/^v\d+\.\d+$/.test(version), 'Expected Graph VERSION vN.0')
    const data = await request('https://graph.facebook.com/' + version + '/act_' + id + '/insights' + params({
      level: byAd ? 'ad' : 'campaign', time_range: JSON.stringify({ since: start, until: end }), limit: 100,
      fields: 'campaign_name,spend,account_currency,impressions,' + (byAd ? 'ad_name,inline_link_clicks' : 'clicks'),
    }), auth)
    rows = data.data.map(r => [byAd ? r.campaign_name + ' / ' + r.ad_name : r.campaign_name,
      r.spend, r.account_currency, r.impressions, byAd ? r.inline_link_clicks : r.clicks])
    metric = byAd ? 'link clicks' : 'all clicks'
    more = data.paging?.next
  } else if (name === 'reddit') {
    const stop = new Date(Date.parse(end) + 86400000).toISOString().slice(0, 10)
    const data = await request('https://ads-api.reddit.com/api/v3/ad_accounts/' + id + '/reports',
      { ...auth, 'User-Agent': 'TrinketReporting/1.0' }, { data: {
        starts_at: start + 'T00:00:00Z', ends_at: stop + 'T00:00:00Z',
        breakdowns: ['CAMPAIGN_ID'], fields: ['CAMPAIGN_ID', 'SPEND', 'CURRENCY', 'IMPRESSIONS', 'CLICKS'],
      } })
    rows = data.data.metrics.map(r => [r.campaign_id, micros(r.spend), r.currency, r.impressions, r.clicks])
    more = data.pagination.next_url
  } else {
    const data = await request('https://business-api.tiktok.com/open_api/v1.3/report/integrated/get/' + params({
      advertiser_id: id, report_type: 'BASIC', data_level: byAd ? 'AUCTION_AD' : 'AUCTION_CAMPAIGN',
      dimensions: byAd ? '["ad_id"]' : '["campaign_id"]',
      metrics: JSON.stringify(['campaign_name', ...(byAd ? ['ad_name'] : []), 'spend', 'currency', 'impressions', 'clicks']),
      start_date: start, end_date: end, page_size: 100,
    }), { 'Access-Token': get('TOKEN') })
    check(data.code === 0, 'TikTok report rejected')
    rows = data.data.list.map(({ metrics: m }) => [byAd ? m.campaign_name + ' / ' + m.ad_name : m.campaign_name,
      m.spend, m.currency, m.impressions, m.clicks])
    more = data.data.page_info.total_page > 1
  }
  rows.sort((a, b) => (b[1] ?? -Infinity) - (a[1] ?? -Infinity))
  return [start + ' to ' + end + (name === 'reddit' ? ' UTC' : ' account dates') +
    ' | ' + (byAd ? 'ad' : 'campaign') + ' | spend | impressions | ' + metric + (byAd ? ' | cost per click' : '') + (more ? ' | PARTIAL first API page' : ''),
    ...rows.map(([label, spend, currency, impressions, clicks]) =>
      [label ?? '?', (spend ?? '?') + ' ' + (currency ?? '?'), impressions ?? '?', clicks ?? '?',
        ...(byAd ? [Number(clicks) > 0 && spend != null ? (Number(spend) / Number(clicks)).toFixed(2) : '?'] : [])].join(' | '))]
}

const tenjinFile = config + 'tenjin-token'
const hasTenjin = () => Boolean(process.env.TRINKET_TENJIN_TOKEN || existsSync(tenjinFile))
const channels = { apple: 'Apple Ads', google: 'Google Ads', meta: 'Meta', reddit: 'Reddit', tiktok: 'TikTok' }
const dimensions = new Map([
  ['channel', 'channel,app'], ['campaign', 'campaign'], ['country', 'channel,app,country'],
  // Campaign grouping strips the app and channel identifiers from Apple copies.
  ['skan-apple-events', 'channel,app,conversion_value'],
  ['skan-network-events', 'channel,app,campaign,conversion_value'],
  ['creative', 'creative'], ['skan-apple', 'channel,app'], ['skan-network', 'channel,app'],
])

async function tenjin(start, end, group, daily, network) {
  const token = process.env.TRINKET_TENJIN_TOKEN || readFileSync(tenjinFile, 'utf8').trim()
  const skan = group.startsWith('skan-')
  const events = skan && group.endsWith('-events')
  const report = skan ? (group.startsWith('skan-apple') ? 'skan_apple' : 'skan_ad_network') : 'spend'
  const metrics = skan ? 'first_download_count,redownload_count,conversion_value_count'
    : 'spend,impressions,clicks,installs,tracked_installs'
  const granularity = daily ? 'daily' : 'totals-daily'
  const rows = []
  let count
  for (let page = 1; ; page++) {
    const url = 'https://api.tenjin.com/v2/reports/' + report + params({
      start_date: start, end_date: end, group_by: dimensions.get(group), granularity, metrics, page, per_page: 1000,
    })
    const { data, meta } = await request(url, { Authorization: 'Bearer ' + token })
    check(meta.start_date === start && meta.end_date === end && meta.granularity === granularity,
      'Unexpected Tenjin reporting window')
    count ??= meta.count
    rows.push(...data.map(r => r.attributes))
    check(Number.isSafeInteger(count) && count === meta.count && rows.length <= count &&
      (rows.length === count || data.length > 0), 'Incomplete Tenjin report')
    if (rows.length === count) break
  }
  const selected = rows.filter(r => String(r.store_id) === app && r.platform === 'ios' &&
    r.ad_network_name !== 'Organic' && (!network || r.ad_network_name === network))
  check(!rows.length || rows.some(r => r.store_id && r.platform), 'Missing Tenjin app identifiers')
  const title = ['Tenjin', start, end, 'UTC', group, daily ? 'daily' : 'total'].join(' ')
  const columns = skan ? 'first | redownload | CV count (postbacks, do not add sources)'
    : 'USD | impressions | clicks/taps | network installs | Tenjin installs'
  const notices = []
  if (events) notices.push('fine CV 1 = paid unlock signal, not sales units. Missing CV is unknown')
  if (group === 'channel' && !network) {
    const absent = Object.values(channels).filter(name => !selected.some(r => r.ad_network_name === name))
    if (absent.length) notices.push('No rows: ' + absent.join(', '))
  }
  if (!selected.length) notices.push('No paid rows, installs unknown')
  if (group === 'creative') notices.push('Partial creative coverage')
  if (group === 'channel' && !network && !daily && selected.length && selected.every(r => Number.isFinite(r.spend))) {
    notices.push('reported USD ' + selected.reduce((sum, r) => sum + r.spend, 0).toFixed(2))
  }
  selected.sort((a, b) => (b.date ?? '').localeCompare(a.date ?? '') || (b.spend ?? -1) - (a.spend ?? -1))
  return [[title, columns, ...notices].join(' | '), ...selected.map(r => {
    // Decode only Trinket's Apple postback schema. A hidden CV is not an open.
    const cv = r.conversion_value
    const signal = cv == null ? 'CV unknown' : cv === 1 ? 'CV 1 paid unlock'
      : cv === 0 ? 'CV 0 open' : 'CV ' + cv + ' unmapped'
    const label = [r.date, r.ad_network_name, r.country, events && signal,
      events && report !== 'skan_apple' ? r.campaign_name || r.campaign_id || 'campaign unknown' : r.name].filter(Boolean).join(' / ')
      .replaceAll('|', '/').slice(0, 240)
    const values = skan ? [r.first_download_count, r.redownload_count, r.conversion_value_count]
      : [r.spend == null ? null : Number(r.spend).toFixed(2), r.impressions, r.clicks, r.installs, r.tracked_installs]
    return [label, ...values.map(n => n ?? '?')].join(' | ')
  })]
}

function validDate(date) {
  return /^\d{4}-\d{2}-\d{2}$/.test(date) && Number.isFinite(Date.parse(date)) &&
    new Date(date).toISOString().startsWith(date)
}

function printPage(lines, match, offset) {
  const matches = lines.filter(line => line.toLowerCase().includes((match ?? '').toLowerCase()))
  for (const line of matches.slice(offset, offset + 5)) console.log(line.replace(/[\x00-\x1f]/g, ' ').slice(0, 400))
  if (matches.length <= offset) console.log('No matching rows on this page')
  if (matches.length > offset + 5) console.log(matches.length, 'matches, next --offset', offset + 5)
}

async function main() {
  const { positionals: [source, start, end = start, extra], values } = parseArgs({
    args: process.argv.slice(2), allowPositionals: true, options: {
      group: { type: 'string' }, daily: { type: 'boolean' }, direct: { type: 'boolean' }, ads: { type: 'boolean' },
      match: { type: 'string' }, offset: { type: 'string', default: '0' } },
  })
  if (source === 'links') return destinations(process.argv.slice(3))
  const usage = 'Use links URL... | status | store | downloads | tenjin/' + networks.join('/') + '/all YYYY-MM-DD [YYYY-MM-DD] [--match text] [--offset N] [--group ' +
    [...dimensions.keys()].join('/') + '] [--daily] [--direct] [--ads, meta or tiktok only]'
  const offset = Number(values.offset)
  check(Number.isSafeInteger(offset) && offset >= 0 && !extra, usage)
  const ads = networks.includes(source) || source === 'all' || source === 'tenjin'
  const consolidated = source === 'tenjin' || (ads && !values.direct && !values.ads && hasTenjin())
  const group = values.group ?? (networks.includes(source) ? 'campaign' : 'channel')
  check(dimensions.has(group) && (!values.direct || (ads && source !== 'tenjin')) &&
    (consolidated || (!values.daily && !values.group)) &&
    (!values.ads || ['meta', 'tiktok'].includes(source)), usage)
  check(ads ? validDate(start) && validDate(end) && start <= end :
    ['store', 'downloads', 'status'].includes(source) && !start, usage)
  if (source === 'status') console.log('Tenjin', hasTenjin() ? 'configured (unverified), default for all five' : 'needs token')
  if (consolidated) {
    check(hasTenjin(), 'Missing Tenjin token')
    const rows = await tenjin(start, end, group, values.daily, channels[source])
    console.log(rows.shift())
    if (rows.length) printPage(rows, values.match, offset)
    return
  }
  if (source === 'status') console.log('Optional direct connections:')
  for (const name of ['all', 'status'].includes(source) ? networks : [source]) {
    try {
      if (source === 'status') {
        settings(name)
        console.log(name, 'configured (unverified)')
        continue
      }
      const lines = ads ? await campaigns(name, start, end, values.ads) : source === 'store' ? await store(values.match) : await downloads()
      if (ads || source === 'downloads') console.log(name, lines.shift())
      printPage(lines, values.match, offset)
    } catch (error) {
      console.log(name, error instanceof ReportError ? error.message : 'Check local configuration, network or response schema')
      if (source !== 'status') process.exitCode = 1
    }
  }
}

main().catch(error => {
  console.error(error instanceof ReportError ? error.message : 'Check options, local credentials, network or report schema')
  process.exitCode = 1
})
