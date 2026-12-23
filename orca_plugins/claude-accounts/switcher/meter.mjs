// Measures how fast replies arrive, for the plugin's speed card. It only watches a copy of the stream: it keeps
// counts and times, never text, and a failure here must not touch the reply itself.
import zlib from 'node:zlib'

const WINDOW_MS = 8000
const running = new Set()
let last = null

/** Rough token count of visible text: CJK is about one token per character, the rest about four characters each. */
export function guess(text) {
  const wide = (text.match(/[\u2e80-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef]/g) || []).length
  return wide + (text.length - wide) / 4
}

function decoder(encoding) {
  if (!encoding || encoding === 'identity') return null
  if (encoding === 'zstd') return zlib.createZstdDecompress()
  if (encoding === 'br') return zlib.createBrotliDecompress()
  if (encoding === 'gzip') return zlib.createGunzip()
  throw new Error('unknown encoding')
}

/** Starts watching one request. Call reply() when headers arrive and end() exactly when the exchange is over. */
export function track(account, now = Date.now) {
  const t = { account, model: '', phase: 'wait', from: now(), first: 0, block: 0, token: 0, byte: 0, exact: 0, marks: [], blind: false }
  let z = null, text = '', done = false
  running.add(t)
  const add = (n) => {
    const at = now()
    t.token = at
    // A file or command arrives in one burst after a silence: spread it over the time it took to write.
    if (n > 0) t.marks.push([at, t.phase === 'tool' ? n * Math.min(1, WINDOW_MS / Math.max(1, at - t.block)) : n])
    while (t.marks.length && t.marks[0][0] < at - WINDOW_MS) t.marks.shift()
  }
  const event = (e) => {
    if (e.type === 'message_start') { t.model = String(e.message?.model ?? '').slice(0, 60); t.first = t.token = now(); t.phase = 'think' }
    else if (e.type === 'content_block_start') {
      const kind = e.content_block?.type ?? ''
      t.phase = kind === 'thinking' ? 'think' : kind.endsWith('tool_use') ? 'tool' : 'write'
      t.token = t.block = now()
    }
    else if (e.type === 'content_block_delta') {
      const d = e.delta ?? {}
      add(d.type === 'thinking_delta' ? Number(d.estimated_tokens) || guess(d.thinking ?? '') : guess(d.text ?? d.partial_json ?? ''))
    } else if (e.type === 'message_delta') t.exact = Number(e.usage?.output_tokens) || 0
  }
  const read = (chunk) => {
    text += chunk
    for (let i; (i = text.indexOf('\n')) >= 0; text = text.slice(i + 1)) {
      const row = text.slice(0, i)
      if (row.startsWith('data:')) try { event(JSON.parse(row.slice(5))) } catch {}
    }
    if (text.length > 4_000_000) text = ''
  }
  const blind = () => { t.blind = true; z = null }
  return {
    reply(res) {
      if (done || res.statusCode !== 200 || !/event-stream/.test(res.headers['content-type'] ?? '')) return
      t.byte = now()
      const utf8 = new TextDecoder()
      const take = (d) => read(utf8.decode(d, { stream: true }))
      try {
        z = decoder(res.headers['content-encoding'])
        z?.on('data', take).on('error', blind)
      } catch { blind() }
      const plain = !z && !t.blind
      res.on('data', (d) => {
        t.byte = now()
        try { if (plain) take(d); else z?.write(d) } catch { blind() }
      })
    },
    end() {
      if (done) return
      done = true
      running.delete(t)
      const ms = t.token - t.first
      if (t.exact >= 50 && ms >= 1000) last = { rate: Math.round((t.exact * 1000) / ms), at: now() }
      const old = z
      z = null
      old?.destroy()
    }
  }
}

/** Times are how long ago, in ms, so the reader needs no shared clock. */
export function report(now = Date.now()) {
  return {
    meter: 1,
    active: [...running].map((t) => {
      const sum = t.marks.reduce((a, [at, n]) => (at >= now - WINDOW_MS ? a + n : a), 0)
      return {
        account: t.account, model: t.model, phase: t.phase, blind: t.blind, ms: now - t.from,
        streamMs: t.first ? now - t.first : null, quietMs: t.token ? now - t.token : null, silentMs: t.byte ? now - t.byte : null,
        rate: t.first ? Math.round((sum * 1000) / Math.max(1000, Math.min(WINDOW_MS, now - t.first))) : 0
      }
    }),
    last: last && { rate: last.rate, agoMs: now - last.at }
  }
}
