import { createHash, createPublicKey, verify } from 'node:crypto'

// Apple's production P-256 key for AdAttributionKit and SKAdNetwork 2.1+.
// https://developer.apple.com/documentation/adattributionkit/verifying-a-postback
const apple = createPublicKey({
  key: Buffer.from('MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEWdp8GPcGqmhgzEFj9Z2nSpQVddayaPe4FMzqM9wib1+aHaaIzoHoLN9zW4K8y4SPykE3YVK3sVqW6Af0lfx3gg==', 'base64'),
  format: 'der', type: 'spki'
})
const decode = part => JSON.parse(Buffer.from(part, 'base64url').toString('utf8'))

function attributionKit(message, key) {
  const parts = message['jws-string'].split('.')
  if (parts.length !== 3) return
  const [header, payload, signature] = parts
  const { alg, kid } = decode(header)
  if (alg !== 'ES256' || kid !== 'apple-cas-identifier/0') return
  if (!verify('sha256', Buffer.from(header + '.' + payload),
    { key, dsaEncoding: 'ieee-p1363' }, Buffer.from(signature, 'base64url'))) return
  const claims = decode(payload)
  if (claims['did-win'] !== true || claims['advertised-item-identifier'] !== 6811284921) return
  return {
    id: claims['postback-identifier'], network: claims['ad-network-identifier'],
    source: claims['source-identifier'], kind: claims['conversion-type'],
    sequence: claims['postback-sequence-index']
  }
}

// https://developer.apple.com/documentation/storekit/verifying-an-install-validation-postback
export function validSKSignature(m, key = apple) {
  const v4 = m.version === '4.0'
  if (!v4 && m.version !== '3.0') return false
  const fields = ['version', 'ad-network-id', v4 ? 'source-identifier' : 'campaign-id',
    'app-id', 'transaction-id', 'redownload']
  if ('source-app-id' in m) fields.push('source-app-id')
  else if (v4 && 'source-domain' in m) fields.push('source-domain')
  fields.push('fidelity-type', 'did-win')
  if (v4) fields.push('postback-sequence-index')
  if (fields.some(f => !['string','number','boolean'].includes(typeof m[f]) ||
    String(m[f]).includes('\u2063'))) return false
  return verify('sha256', Buffer.from(fields.map(f => m[f]).join('\u2063')), key,
    Buffer.from(m['attribution-signature'], 'base64'))
}

function skan(m, key) {
  if (m['app-id'] !== 6811284921 || m['did-win'] !== true ||
      typeof m.redownload !== 'boolean' || !validSKSignature(m, key)) return
  return {
    id: m['transaction-id'], network: m['ad-network-id'],
    source: m.version === '4.0' ? m['source-identifier'] : String(m['campaign-id']),
    kind: m.redownload ? 'redownload' : 'download',
    sequence: m.version === '4.0' ? m['postback-sequence-index'] : 0
  }
}

export const paths = ['appattribution', 'skadnetwork'].map(name =>
  '/.well-known/' + name + '/report-attribution/')

// Only the signed envelope establishes attribution. Conversion hints are unsigned.
export function record(path, body, key = apple) {
  try {
    const m = JSON.parse(body)
    const event = path === paths[0] ? attributionKit(m, key) : path === paths[1] ? skan(m, key) : null
    if (!event || !['download', 'redownload'].includes(event.kind) ||
        ![0,1,2].includes(event.sequence) || typeof event.id !== 'string' ||
        !/^[a-f0-9-]{36}$/i.test(event.id) || typeof event.network !== 'string' ||
        !/^[a-z0-9.-]{1,128}$/i.test(event.network) || !/^\d{1,4}$/.test(event.source)) return
    const { id, ...row } = event
    const fine = m['conversion-value']
    const coarse = m['coarse-conversion-value']
    const hint = fine !== undefined && coarse !== undefined ? 'unknown'
      : fine === 1 || coarse === 'high' ? 'unlock'
      : fine === 0 || coarse === 'low' ? 'open' : 'unknown'
    return {
      hash: createHash('sha256').update(id.toLowerCase()).digest('hex'),
      row: { ...row, hint, received: new Date().toISOString().slice(0, 10) }
    }
  } catch {
    return
  }
}

export async function receive(request, save, key = apple) {
  const path = new URL(request.url).pathname.replace(/\/?$/, '/')
  if (!paths.includes(path) || request.method !== 'POST') return new Response(null, { status: 404 })
  if (Number(request.headers.get('content-length')) > 16384) return new Response(null, { status: 413 })
  let body = ''
  for await (const bytes of request.body ?? []) {
    body += Buffer.from(bytes).toString('latin1')
    if (body.length > 16384) return new Response(null, { status: 413 })
  }
  const entry = record(path, Buffer.from(body, 'latin1').toString('utf8'), key)
  if (entry) {
    try {
      await save(entry.hash, entry.row)
    } catch {
      return new Response(null, { status: 500 }) // Ask iOS to retry.
    }
  }
  return new Response(null, { status: 200 })
}
