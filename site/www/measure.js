// Used on both sides of the race: in the worker for bsoup, and on the page for the browser's own parser.
/**
 * Times one run of `job`, up to `runs` times, or fewer once `budget` ms have gone, but at least three. A
 * browser's clock is too coarse for a small page, so each time is for as many in a row as take 10 ms,
 * divided by how many that was. It yields after each, so that a page can stay alive in between.
 */
export function* timing(job, runs, budget) {
  const time = n => {
    const from = performance.now()
    for (let i = 0; i < n; i++) job()
    return performance.now() - from
  }
  const end = performance.now() + budget
  let many = 1
  for (let took = time(1); took < 10 && many < 1e5; took = time(many)) {
    many = Math.ceil(many * Math.min(10, 12 / Math.max(took, 0.1)))
    yield
  }
  for (let i = 0; i < runs && (i < 3 || performance.now() < end); i++) yield time(many) / many
}
