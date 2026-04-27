// API client — small wrapper around fetch for the FastAPI backend.

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export async function checkHealth() {
  const res = await fetch(`${API_BASE_URL}/health`)
  if (!res.ok) throw new Error(`Health check failed: ${res.status}`)
  return res.json()
}

export async function ingestDocuments(documents, metadatas = null) {
  const res = await fetch(`${API_BASE_URL}/ingest`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ documents, metadatas }),
  })
  if (!res.ok) {
    const t = await res.text()
    throw new Error(`Ingest failed: ${res.status} ${t}`)
  }
  return res.json()
}

/**
 * POST /chat with stream=true. Returns the raw Response so callers
 * can read the SSE body themselves.
 */
export async function postChatStream({ message, history, signal }) {
  const res = await fetch(`${API_BASE_URL}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
    },
    body: JSON.stringify({ message, history, stream: true }),
    signal,
  })
  if (!res.ok || !res.body) {
    const t = await res.text().catch(() => '')
    throw new Error(`Chat stream failed: ${res.status} ${t}`)
  }
  return res
}
