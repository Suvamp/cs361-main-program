// Story 2 (Save route) list + Story 3 (View route timing) display.

function TimingLine({ timing, timingBusy, onRefresh, busy }) {
  if (timingBusy) return <p className="hint">Checking current timing...</p>
  if (!timing) return null

  const { current_min, typical_min, delta_min } = timing
  let indicator = null
  if (typical_min == null) {
    indicator = <span className="timing-neutral">No history yet — this reading starts it.</span>
  } else if (delta_min >= 1) {
    indicator = <span className="timing-slow">▲ {delta_min} min slower than usual</span>
  } else if (delta_min <= -1) {
    indicator = <span className="timing-fast">▼ {Math.abs(delta_min)} min faster than usual</span>
  } else {
    indicator = <span className="timing-neutral">≈ about usual</span>
  }

  return (
    <div className="timing">
      <p className="timing-main">
        Current: {current_min} min
        {typical_min != null && <> · Typical: {typical_min} min</>}
      </p>
      <p className="timing-indicator">{indicator}</p>
      <button className="linkish" onClick={onRefresh} disabled={busy}>
        Refresh timing
      </button>
    </div>
  )
}

export default function SavedRoutes({
  savedRoutes, activeSavedId, timing, timingBusy, busy,
  onLoadSaved, onDeleteSaved, onRefreshTiming,
}) {
  if (savedRoutes.length === 0) return null

  return (
    <div className="saved">
      <h2 className="saved-title">Saved routes</h2>
      {/* IH1: why this list exists */}
      <p className="benefit">Click a route to show it on the map and compare
        today's drive time with its usual time.</p>
      <ul className="saved-list">
        {savedRoutes.map((r) => (
          <li key={r.id} className={r.id === activeSavedId ? 'active' : ''}>
            <div className="saved-row">
              <button
                className="saved-name"
                onClick={() => onLoadSaved(r.id)}
                disabled={busy}
                title={`${r.origin.name} → ${r.destination.name}`}
              >
                {r.name}
              </button>
              <button
                className="delete"
                onClick={() => onDeleteSaved(r.id, r.name)}
                disabled={busy}
                aria-label={`Delete saved route ${r.name}`}
              >
                Delete
              </button>
            </div>
            <p className="saved-meta">
              {r.distance_km} km · {r.duration_min} min when saved
            </p>
            {r.id === activeSavedId && (
              <TimingLine
                timing={timing}
                timingBusy={timingBusy}
                busy={busy}
                onRefresh={() => onRefreshTiming(r.id)}
              />
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}
