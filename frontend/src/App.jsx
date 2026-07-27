import { useEffect, useRef, useState } from 'react'
import maplibregl from 'maplibre-gl'
import {
  geocode, reverseGeocode, getRoute,
  saveRoute, listSavedRoutes, getSavedRoute, deleteSavedRoute, getRouteTiming,
} from './api.js'
import SearchPanel from './components/SearchPanel.jsx'

// Redlands-ish center; matches the Inland Empire data clip.
const INITIAL_VIEW = { center: [-117.35, 34.02], zoom: 10 }
const MAP_STYLE = 'https://tiles.openfreemap.org/styles/liberty'

const ROUTE_SOURCE = 'route'
const ROUTE_LAYER = 'route-line'

const EMPTY_HINT = 'Click the map or search to set a starting point.'

export default function App() {
  const mapContainer = useRef(null)
  const mapRef = useRef(null)
  const markersRef = useRef({ origin: null, destination: null })
  const skipRouteRef = useRef(false)   // set when a saved route is loaded

  const [origin, setOrigin] = useState(null)       // { name, lat, lon }
  const [destination, setDestination] = useState(null)
  const [route, setRoute] = useState(null)         // GeoJSON Feature
  const [status, setStatus] = useState(EMPTY_HINT)
  const [busy, setBusy] = useState(false)

  const [savedRoutes, setSavedRoutes] = useState([])
  const [activeSavedId, setActiveSavedId] = useState(null)
  const [timing, setTiming] = useState(null)       // { current_min, typical_min, ... }
  const [timingBusy, setTimingBusy] = useState(false)
  const [lastCleared, setLastCleared] = useState(null)  // undo buffer (IH5)

  // --- Map lifecycle ---------------------------------------------------
  useEffect(() => {
    const map = new maplibregl.Map({
      container: mapContainer.current,
      style: MAP_STYLE,
      ...INITIAL_VIEW,
    })
    map.addControl(new maplibregl.NavigationControl(), 'bottom-right')

    map.on('load', () => {
      map.addSource(ROUTE_SOURCE, {
        type: 'geojson',
        data: { type: 'FeatureCollection', features: [] },
      })
      map.addLayer({
        id: ROUTE_LAYER,
        type: 'line',
        source: ROUTE_SOURCE,
        layout: { 'line-join': 'round', 'line-cap': 'round' },
        paint: { 'line-color': '#2563eb', 'line-width': 5, 'line-opacity': 0.85 },
      })
    })

    mapRef.current = map
    return () => map.remove()
  }, [])

  // Load the saved-routes list once at startup (Story 2 persistence).
  useEffect(() => { refreshSavedRoutes() }, [])

  async function refreshSavedRoutes() {
    try {
      setSavedRoutes(await listSavedRoutes())
    } catch {
      // API not up yet; the list stays empty and can be refreshed by saving.
    }
  }

  // Map clicks fill origin first, then destination.
  useEffect(() => {
    const map = mapRef.current
    if (!map) return
    const onClick = async (e) => {
      const { lat, lng } = e.lngLat
      const slot = !origin ? 'origin' : !destination ? 'destination' : null
      if (!slot) return
      try {
        const place = await reverseGeocode(lat, lng)
        if (slot === 'origin') setOrigin(place)
        else setDestination(place)
      } catch {
        const place = { name: `${lat.toFixed(5)}, ${lng.toFixed(5)}`, lat, lon: lng }
        if (slot === 'origin') setOrigin(place)
        else setDestination(place)
      }
      if (slot === 'origin') {
        setStatus('Now click the map or search to set a destination.')
      }
      setActiveSavedId(null)
      setTiming(null)
    }
    map.on('click', onClick)
    return () => map.off('click', onClick)
  }, [origin, destination])

  // --- Markers ----------------------------------------------------------
  useEffect(() => {
    updateMarker('origin', origin, '#16a34a')
    updateMarker('destination', destination, '#dc2626')
  }, [origin, destination])

  function updateMarker(key, place, color) {
    const map = mapRef.current
    if (!map) return
    markersRef.current[key]?.remove()
    markersRef.current[key] = null
    if (place) {
      markersRef.current[key] = new maplibregl.Marker({ color })
        .setLngLat([place.lon, place.lat])
        .addTo(map)
    }
  }

  // --- Routing ----------------------------------------------------------
  useEffect(() => {
    if (!origin || !destination) return
    if (skipRouteRef.current) {
      // A saved route was just loaded; don't recompute over it.
      skipRouteRef.current = false
      return
    }
    let cancelled = false
    async function fetchRoute() {
      setBusy(true)
      setStatus('Routing...')
      try {
        const feature = await getRoute(
          { lat: origin.lat, lon: origin.lon },
          { lat: destination.lat, lon: destination.lon },
        )
        if (cancelled) return
        setRoute(feature)
        drawRoute(feature)
        setStatus('Route ready. You can save it below to track its timing.')
      } catch (err) {
        if (!cancelled) { setRoute(null); setStatus(err.message) }
      } finally {
        if (!cancelled) setBusy(false)
      }
    }
    fetchRoute()
    return () => { cancelled = true }
  }, [origin, destination])

  function drawRoute(feature) {
    const map = mapRef.current
    const source = map?.getSource(ROUTE_SOURCE)
    if (!source) return
    source.setData(feature)
    const coords = feature.geometry.coordinates
    const bounds = coords.reduce(
      (b, c) => b.extend(c),
      new maplibregl.LngLatBounds(coords[0], coords[0]),
    )
    map.fitBounds(bounds, { padding: 80 })
  }

  async function handleSearch(slot, query) {
    setBusy(true)
    setStatus('Searching...')
    try {
      const place = await geocode(query)
      setActiveSavedId(null)
      setTiming(null)
      if (slot === 'origin') {
        setOrigin(place)
        if (!destination) setStatus('Now click the map or search to set a destination.')
        else setStatus('')
      } else {
        setDestination(place)
        if (!origin) setStatus('Now set a starting point.')
        else setStatus('')
      }
      mapRef.current?.flyTo({ center: [place.lon, place.lat], zoom: 13 })
    } catch (err) {
      setStatus(err.message)
    } finally {
      setBusy(false)
    }
  }

  function handleClear() {
    if (origin || destination || route) {
      setLastCleared({ origin, destination, route })  // enable undo (IH5)
    }
    setOrigin(null)
    setDestination(null)
    setRoute(null)
    setActiveSavedId(null)
    setTiming(null)
    mapRef.current?.getSource(ROUTE_SOURCE)?.setData(
      { type: 'FeatureCollection', features: [] },
    )
    setStatus('Cleared. Use Undo to bring the route back, or start a new one.')
  }

  function handleUndoClear() {
    if (!lastCleared) return
    skipRouteRef.current = !!lastCleared.route
    setOrigin(lastCleared.origin)
    setDestination(lastCleared.destination)
    setRoute(lastCleared.route)
    if (lastCleared.route) drawRoute(lastCleared.route)
    setLastCleared(null)
    setStatus('Restored your previous route.')
  }

  // --- Story 2: save / load / delete ------------------------------------
  async function handleSaveRoute(name) {
    if (!route || !origin || !destination) return
    setBusy(true)
    setStatus('Saving route...')
    try {
      const saved = await saveRoute({ name, origin, destination, route })
      await refreshSavedRoutes()
      setActiveSavedId(saved.id)
      setStatus(`Saved '${saved.name}'. It will still be here after a reload.`)
    } catch (err) {
      setStatus(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleLoadSaved(id) {
    setBusy(true)
    setStatus('Loading saved route...')
    setTiming(null)
    try {
      const feature = await getSavedRoute(id)
      const props = feature.properties
      skipRouteRef.current = true
      setOrigin(props.origin)
      setDestination(props.destination)
      setRoute(feature)
      drawRoute(feature)
      setActiveSavedId(id)
      setStatus(`Loaded '${props.name}'.`)
      // Story 3: fetching a saved route also refreshes its timing record.
      await refreshTiming(id)
    } catch (err) {
      setStatus(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function refreshTiming(id) {
    setTimingBusy(true)
    try {
      setTiming(await getRouteTiming(id))
    } catch (err) {
      setTiming(null)
      setStatus(err.message)
    } finally {
      setTimingBusy(false)
    }
  }

  async function handleDeleteSaved(id, name) {
    const ok = window.confirm(`Delete '${name}'? This can't be undone.`)
    if (!ok) return
    try {
      await deleteSavedRoute(id)
      await refreshSavedRoutes()
      if (activeSavedId === id) {
        setActiveSavedId(null)
        setTiming(null)
      }
      setStatus(`Deleted '${name}'.`)
    } catch (err) {
      setStatus(err.message)
    }
  }

  return (
    <div className="app">
      <div ref={mapContainer} className="map" />
      <SearchPanel
        origin={origin}
        destination={destination}
        route={route}
        status={status}
        busy={busy}
        canUndoClear={!!lastCleared}
        savedRoutes={savedRoutes}
        activeSavedId={activeSavedId}
        timing={timing}
        timingBusy={timingBusy}
        onSearch={handleSearch}
        onClear={handleClear}
        onUndoClear={handleUndoClear}
        onSaveRoute={handleSaveRoute}
        onLoadSaved={handleLoadSaved}
        onDeleteSaved={handleDeleteSaved}
        onRefreshTiming={refreshTiming}
      />
    </div>
  )
}
