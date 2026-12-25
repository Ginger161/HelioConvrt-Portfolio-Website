// Tells the page which country and state the visitor is in, so it can open on contracts near them.
const NAMES = { 'District of Columbia': 'Washington DC', 'Québec': 'Quebec', 'Australian Capital Territory': 'ACT' }
export default async (request, context) => {
  const response = await context.next()
  const country = context.geo?.country?.code?.toLowerCase()
  if (!country || !(response.headers.get('content-type') || '').includes('text/html')) return response
  const area = context.geo.subdivision?.name || '', place = `${country}|${NAMES[area] || area}`.replace(/[^\p{L}\p{N} |.'-]/gu, '').replace(/'/g, '&#39;')
  const html = (await response.text()).replace('<html ', () => `<html data-place="${place}" `)
  const headers = new Headers(response.headers)
  headers.delete('content-length'); headers.delete('etag'); headers.set('cache-control', 'private, no-cache')
  return new Response(html, { status: response.status, headers })
}
export const config = { path: '/', onError: 'bypass' }
