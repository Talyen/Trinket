// Optional Vercel Node function. No public report route or request logging.
import { put, head } from '@vercel/blob'
import { receive } from './receiver.mjs'

async function save(hash, row) {
  const path = 'postbacks/' + hash + '.json'
  try {
    await put(path, JSON.stringify(row), {
      access: 'private', allowOverwrite: false, addRandomSuffix: false,
      contentType: 'application/json'
    })
  } catch (error) {
    // Treat an existing immutable record as a successful retry. If storage
    // cannot confirm it, let the device retry after a 500 response.
    const existing = await head(path)
    if (existing?.pathname !== path) throw error
  }
}

export default async function handler(req, res) {
  const request = new Request(new URL(req.url, 'https://localhost'), {
    method: req.method,
    body: req.method === 'POST' ? req : undefined,
    duplex: 'half'
  })
  const response = await receive(request, save)
  res.writeHead(response.status).end()
}
