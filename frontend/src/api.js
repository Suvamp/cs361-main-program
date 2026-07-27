// Single place the frontend talks to the backend. The Vite proxy forwards
// /api/* to FastAPI on :8000, so no hardcoded hosts leak into components.

async function fail(resp, fallback) {
  const body = await resp.json().catch(() => ({}))
  const detail = typeof body.detail === 'string' ? body.detail : null
  throw new Error(detail ?? `${fallback} (${resp.status})`)
}

export async function geocode(query) {
  const resp = await fetch(`/api/geocode?q=${encodeURIComponent(query)}&limit=1`)
  if (!resp.ok) await fail(resp, 'Geocoding failed')
  const results = await resp.json()
  return results[0]
}

export async function reverseGeocode(lat, lon) {
  const resp = await fetch(`/api/geocode/reverse?lat=${lat}&lon=${lon}`)
  if (!resp.ok) throw new Error(`Reverse geocoding failed (${resp.status})`)
  return resp.json()
}

export async function getRoute(origin, destination) {
  const start = performance.now()
  const resp = await fetch('/api/route', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ origin, destination }),
  })
  if (!resp.ok) await fail(resp, 'Routing failed')
  const feature = await resp.json()
  // Client-observed latency, alongside the server's X-Response-Time-Ms:
  // both matter for the Responsiveness quality attribute.
  feature.properties.client_latency_ms = Math.round(performance.now() - start)
  feature.properties.server_latency_ms =
    parseFloat(resp.headers.get('X-Response-Time-Ms')) || null
  return feature
}

// --- Saved routes (Story 2) ---------------------------------------------

export async function saveRoute({ name, origin, destination, route }) {
  const resp = await fetch('/api/routes', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name,
      origin: { name: origin.name, lat: origin.lat, lon: origin.lon },
      destination: { name: destination.name, lat: destination.lat, lon: destination.lon },
      coordinates: route.geometry.coordinates,
      distance_km: route.properties.distance_km,
      duration_min: route.properties.duration_min,
    }),
  })
  if (!resp.ok) await fail(resp, 'Saving failed')
  return resp.json()
}

export async function listSavedRoutes() {
  const resp = await fetch('/api/routes')
  if (!resp.ok) await fail(resp, 'Loading saved routes failed')
  return resp.json()
}

export async function getSavedRoute(id) {
  const resp = await fetch(`/api/routes/${id}`)
  if (!resp.ok) await fail(resp, 'Loading route failed')
  return resp.json()
}

export async function deleteSavedRoute(id) {
  const resp = await fetch(`/api/routes/${id}`, { method: 'DELETE' })
  if (!resp.ok) await fail(resp, 'Deleting failed')
}

// --- Route timing (Story 3) ---------------------------------------------

export async function getRouteTiming(id) {
  const resp = await fetch(`/api/routes/${id}/timing`)
  if (!resp.ok) await fail(resp, 'Timing check failed')
  return resp.json()
}
