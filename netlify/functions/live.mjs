// Contract data, refreshed by .github/workflows/contracts.yml on the "data" branch and cached at Netlify's edge.
const BASE = 'https://raw.githubusercontent.com/Ginger161/HelioConvrt-Portfolio-Website/data/'
const OK = /^((feed|awards)(-(us|ca|au|all))?|d\/(gb|us|ca|au)\/[0-9A-F]{8})\.json$/
export default async (req) => {
  const name = new URL(req.url).pathname.slice('/live/'.length)
  const fail = (status) => new Response('null', { status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } })
  if (!OK.test(name)) return fail(404)
  // If GitHub cannot be reached, serve the copy that shipped with the site.
  const spare = async (status) => {
    if (name.startsWith('d/')) return fail(status)
    const r = await fetch(new URL('/data/' + name, req.url)).catch(() => null)
    return r?.ok ? new Response(await r.text(), { headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex' } }) : fail(status)
  }
  try {
    const r = await fetch(BASE + name, { signal: AbortSignal.timeout(8000) })
    if (!r.ok) return spare(r.status === 404 ? 404 : 502)
    return new Response(await r.text(), { headers: {
      'Content-Type': 'application/json; charset=utf-8', 'X-Robots-Tag': 'noindex', 'Cache-Control': 'public, max-age=0, must-revalidate',
      'Netlify-CDN-Cache-Control': 'public, durable, max-age=300, stale-while-revalidate=86400' } })
  } catch { return spare(502) }
}
export const config = { path: '/live/*' }
