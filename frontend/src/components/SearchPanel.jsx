import { useState } from 'react'
import SavedRoutes from './SavedRoutes.jsx'

export default function SearchPanel({
  origin, destination, route, status, busy, canUndoClear,
  savedRoutes, activeSavedId, timing, timingBusy,
  onSearch, onClear, onUndoClear,
  onSaveRoute, onLoadSaved, onDeleteSaved, onRefreshTiming,
}) {
  const [fromText, setFromText] = useState('')
  const [toText, setToText] = useState('')
  const [saveName, setSaveName] = useState('')
  const [validation, setValidation] = useState('')

  function submit(slot, text) {
    const q = text.trim()
    if (q.length < 2) {
      // IH8: catch the mistake before the request goes out.
      setValidation('Type at least 2 characters to search.')
      return
    }
    setValidation('')
    if (!busy) onSearch(slot, q)
  }

  function submitSave() {
    const name = saveName.trim()
    if (!name) {
      setValidation('Give the route a name before saving.')
      return
    }
    setValidation('')
    onSaveRoute(name)
    setSaveName('')
  }

  return (
    <aside className="panel">
      <h1 className="brand">RouteWise</h1>
      {/* IH1: what this app is for, in one line */}
      <p className="benefit">
        Get driving directions in the Inland Empire — and save routes you
        drive often to check their timing later.
      </p>

      {/* IH4: familiar From/To labels; IH7: Go button as well as Enter */}
      <label className="field-label" htmlFor="from-input">From</label>
      <div className="field">
        <span className="dot dot-origin" aria-hidden="true" />
        <input
          id="from-input"
          value={fromText}
          placeholder={origin ? origin.name : 'Address or place'}
          onChange={(e) => setFromText(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && submit('origin', fromText)}
          aria-label="Route origin"
        />
        <button
          className="go"
          onClick={() => submit('origin', fromText)}
          disabled={busy || fromText.trim().length < 2}
        >
          Go
        </button>
      </div>

      <label className="field-label" htmlFor="to-input">To</label>
      <div className="field">
        <span className="dot dot-dest" aria-hidden="true" />
        <input
          id="to-input"
          value={toText}
          placeholder={destination ? destination.name : 'Address or place'}
          onChange={(e) => setToText(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && submit('destination', toText)}
          aria-label="Route destination"
        />
        <button
          className="go"
          onClick={() => submit('destination', toText)}
          disabled={busy || toText.trim().length < 2}
        >
          Go
        </button>
      </div>

      <div className="row">
        <button className="clear" onClick={onClear} disabled={busy}>
          Clear route
        </button>
        {/* IH5: back out of an accidental clear */}
        {canUndoClear && (
          <button className="clear" onClick={onUndoClear} disabled={busy}>
            Undo
          </button>
        )}
      </div>

      {validation && <p className="validation" role="alert">{validation}</p>}
      {status && <p className="status" role="status">{status}</p>}
      {/* IH2: set time expectations up front */}
      {!route && !busy && (
        <p className="hint">First route may take ~2 s to calculate.</p>
      )}

      {route && (
        <>
          <dl className="summary">
            <div>
              <dt>Distance</dt>
              <dd>{route.properties.distance_km} km</dd>
            </div>
            <div>
              <dt>Drive time</dt>
              <dd>{route.properties.duration_min} min</dd>
            </div>
          </dl>

          {/* IH3: performance numbers are opt-in, not forced on everyone */}
          {route.properties.client_latency_ms != null && (
            <details className="details">
              <summary>Performance details</summary>
              <p className="hint">
                Calculated in {route.properties.client_latency_ms} ms
                {route.properties.server_latency_ms != null &&
                  ` (server ${Math.round(route.properties.server_latency_ms)} ms)`}
              </p>
            </details>
          )}

          {/* Story 2: save the current route */}
          <div className="save-box">
            <p className="benefit">
              Save this route to check its timing later.
            </p>
            <div className="field">
              <input
                value={saveName}
                placeholder="Name, e.g. Home to campus"
                onChange={(e) => setSaveName(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && submitSave()}
                aria-label="Name for saved route"
              />
              <button
                className="go"
                onClick={submitSave}
                disabled={busy || !saveName.trim()}
              >
                Save
              </button>
            </div>
            <p className="hint">Saving takes a few seconds.</p>
          </div>
        </>
      )}

      <SavedRoutes
        savedRoutes={savedRoutes}
        activeSavedId={activeSavedId}
        timing={timing}
        timingBusy={timingBusy}
        busy={busy}
        onLoadSaved={onLoadSaved}
        onDeleteSaved={onDeleteSaved}
        onRefreshTiming={onRefreshTiming}
      />

      {/* IH3: optional background info, collapsed by default */}
      <details className="details about">
        <summary>About RouteWise</summary>
        <p className="hint">
          Routing and search run locally on OpenStreetMap data for the
          Inland Empire. Saved routes are stored in a local database and
          survive page reloads.
        </p>
      </details>
    </aside>
  )
}
