// Only the public projection is readable. No PostgreSQL or service credentials.
module.exports = async function listings(req, res) {
  res.setHeader('X-Content-Type-Options', 'nosniff')
  if (req.method !== 'GET') return res.status(405).end()
  try {
    const response = await fetch(
      'https://xbbbilwkiiiavphzrxlb.supabase.co/rest/v1/t3_listing_feed?id=eq.1&select=updated_at,listings',
      {
        headers: { apikey: process.env.SUPABASE_PUBLISHABLE_KEY.trim() },
        signal: AbortSignal.timeout(8000)
      }
    )
    if (!response.ok) throw new Error()
    const [feed] = await response.json()
    if (!Array.isArray(feed?.listings)) throw new Error()
    res.setHeader('Cache-Control', 'public, max-age=30, s-maxage=60, stale-while-revalidate=120')
    return res.status(200).json(feed)
  } catch {
    return res.status(503).json({ error: 'Données temporairement indisponibles' })
  }
}
