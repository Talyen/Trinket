import test from 'node:test'
import assert from 'node:assert/strict'
import { generateKeyPairSync, sign } from 'node:crypto'
import { paths, receive, record, validSKSignature } from './receiver.mjs'
import { summarize } from './report.mjs'
import handler from './server.mjs'
import { createServer } from 'node:http'

const { publicKey, privateKey } = generateKeyPairSync('ec', { namedCurve: 'P-256' })
const id = '6aafb7a5-0170-41b5-bbe4-fe71dedf1e31'
const encode = value => Buffer.from(JSON.stringify(value)).toString('base64url')
function message(changes = {}, kid = 'apple-cas-identifier/0') {
  const signed = encode({ kid, alg: 'ES256' }) + '.' + encode({
    'advertised-item-identifier': 6811284921, 'ad-network-identifier': 'example',
    'conversion-type': 'download', 'postback-identifier': id, 'did-win': true,
    'postback-sequence-index': 0, 'source-identifier': '0072', ...changes
  })
  const signature = sign('sha256', Buffer.from(signed),
    { key: privateKey, dsaEncoding: 'ieee-p1363' }).toString('base64url')
  return { 'jws-string': signed + '.' + signature }
}

test('Apple published SKAN 4 vector verifies but cannot count for Trinket', () => {
  const m = { version: '4.0', 'ad-network-id': 'com.example', 'source-identifier': '39',
    'app-id': 525463029, 'transaction-id': id, redownload: false,
    'source-domain': 'example.com', 'fidelity-type': 1, 'did-win': true,
    'coarse-conversion-value': 'high', 'postback-sequence-index': 0,
    'attribution-signature': 'MEUCIQD4rX6eh38qEhuUKHdap345UbmlzA7KEZ1bhWZuYM8MJwIgMnyiiZe6heabDkGwOaKBYrUXQhKtF3P/ERHqkR/XpuA=' }
  assert.ok(validSKSignature(m))
  assert.equal(record(paths[1], JSON.stringify(m)), undefined)
  assert.equal(validSKSignature({ ...m, 'app-id': 6811284921 }), false)
})

test('rejects development, forged, losing, reengagement and other-app reports', () => {
  for (const m of [message({ 'did-win': false }), message({ 'advertised-item-identifier': 42 }),
    message({ 'conversion-type': 're-engagement' }), message({}, 'apple-development-identifier/1')]) {
    assert.equal(record(paths[0], JSON.stringify(m), publicKey), undefined)
  }
  assert.equal(record(paths[0], JSON.stringify(message())), undefined)
})

test('retries share one key and conversion hints never change signed fields', () => {
  const m = message()
  const first = record(paths[0], JSON.stringify(m), publicKey)
  const paid = record(paths[0], JSON.stringify({ ...m, 'conversion-value': 1,
    'conversion-type': 'redownload', email: 'unused' }), publicKey)
  assert.equal(first.hash, paid.hash)
  assert.equal(first.row.hint, 'unknown')
  assert.equal(paid.row.kind, 'download')
  assert.equal(paid.row.hint, 'unlock')
  assert.equal(paid.row.source, '0072')
  assert.ok(!JSON.stringify(paid).includes(id) && !JSON.stringify(paid).includes('unused'))
  const [downloads, repeats] = summarize([paid.row, { ...paid.row, sequence: 1 },
    { ...first.row, kind: 'redownload' }])
  assert.equal(downloads.firstReports, 1)
  assert.equal(downloads.laterUnlockHints, 1)
  assert.equal(repeats.unknownHints, 1)
})

test('both Apple paths acknowledge invalid submissions without writing or exposing data', async () => {
  for (const path of paths) {
    const url = 'https://example.org' + path
    assert.equal((await receive(new Request(url))).status, 404)
    assert.equal((await receive(new Request(url, { method: 'POST', body: '{}' }))).status, 200)
    assert.equal((await receive(new Request(url, { method: 'POST', body: 'x'.repeat(16385) }))).status, 413)
  }
})

test('retry storage failures, retain one immutable record per signed ID', async () => {
  const m = message()
  const request = () => new Request('https://example.org' + paths[0], {
    method: 'POST', body: JSON.stringify(m)
  })
  const saved = new Map()
  const save = (hash, row) => { if (!saved.has(hash)) saved.set(hash, row) }
  assert.equal((await receive(request(), () => { throw Error() }, publicKey)).status, 500)
  await receive(request(), save, publicKey)
  m['conversion-value'] = 1
  await receive(request(), save, publicKey)
  assert.deepEqual([...saved.values()].map(r => r.hint), ['unknown'])
})

test('Node handler routes Apple requests without exposing a public report', async t => {
  const server = createServer(handler)
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve))
  t.after(() => server.close())
  const base = 'http://127.0.0.1:' + server.address().port
  for (const path of paths) {
    assert.equal((await fetch(base + path, { method: 'POST', body: '{}' })).status, 200)
  }
  assert.equal((await fetch(base + '/report')).status, 404)
})
