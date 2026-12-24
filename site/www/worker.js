// What the landing page's search and its playground share: a worker each, and how to say a number.

/** A worker that runs bsoup, started when it is first asked. A trap ends it, and the next job starts another. */
export function scraper() {
  let worker, last = 0
  const waiting = new Map()
  const stop = message => {
    worker?.terminate()
    worker = undefined
    for (const done of waiting.values()) done({ problem: message, lost: true })
    waiting.clear()
  }
  const start = () => {
    worker = new Worker('./live.js', { type: 'module' })
    worker.onmessage = ({ data }) => {
      waiting.get(data.id)?.(data)
      waiting.delete(data.id)
      if (data.broken) stop('bsoup stopped. Try again.')
    }
    worker.onerror = () => stop('The scraper could not load.')
  }
  const ask = job => {
    if (!worker) start()
    return new Promise(done => {
      waiting.set(++last, done)
      worker.postMessage({ id: last, ...job })
    })
  }
  return ask
}

export const number = n => n.toLocaleString('en-GB')
export const count = n => `${number(n)} ${n === 1 ? 'match' : 'matches'}`
export const ms = n => n < 0.1 ? 'under 0.1\u00a0ms' : `${n < 10 ? n.toFixed(1) : number(Math.round(n))}\u00a0ms`
