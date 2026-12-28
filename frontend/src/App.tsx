import { useQuery } from '@tanstack/react-query'
import { CloudOff, CloudSun } from 'lucide-react'

type HealthResponse = {
  status: 'ok' | 'unavailable'
  database: 'ok' | 'unavailable'
}

async function getHealth(): Promise<HealthResponse> {
  const baseUrl = import.meta.env.VITE_API_BASE_URL ?? '/api'
  const response = await fetch(`${baseUrl}/health/`)
  if (!response.ok) {
    throw new Error('Backend health check failed')
  }
  return response.json() as Promise<HealthResponse>
}

export default function App() {
  const health = useQuery({ queryKey: ['health'], queryFn: getHealth })

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="Drive Weather home">
          <CloudSun aria-hidden="true" />
          <span>Drive Weather</span>
        </a>
        <div className="service-status" aria-live="polite">
          {health.isPending ? (
            <span className="status-dot status-pending" />
          ) : health.isError || health.data.database !== 'ok' ? (
            <CloudOff aria-hidden="true" />
          ) : (
            <span className="status-dot status-ready" />
          )}
          <span>
            {health.isPending
              ? 'Connecting to planning services'
              : health.isError || health.data.database !== 'ok'
                ? 'Planning services unavailable'
                : 'Planning services ready'}
          </span>
        </div>
      </header>

      <main className="workspace">
        <h1>Route planning</h1>
        <p>Weather-aware truck route planning</p>
        {health.isError && (
          <button
            className="retry-button"
            type="button"
            onClick={() => void health.refetch()}
          >
            Retry connection
          </button>
        )}
      </main>
    </div>
  )
}
