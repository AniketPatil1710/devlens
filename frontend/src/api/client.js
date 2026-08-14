// Local dev: relative /api path, forwarded to the backend by Vite's dev-server
// proxy (vite.config.js) — that proxy doesn't exist in a production build, so
// a deployed frontend needs VITE_API_BASE_URL set at build time to the real
// backend URL (e.g. https://devlens-api.onrender.com).
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api'

export class ApiError extends Error {
  constructor(status, detail) {
    super(detail || `Request failed with status ${status}`)
    this.status = status
    this.detail = detail
  }
}

async function handleResponse(response) {
  if (!response.ok) {
    let detail
    try {
      detail = (await response.json()).detail
    } catch {
      detail = response.statusText
    }
    throw new ApiError(response.status, detail)
  }
  return response.json()
}

export async function analyzeUsername(username) {
  const response = await fetch(`${API_BASE_URL}/analyze/${encodeURIComponent(username)}`)
  return handleResponse(response)
}

export async function askQuestion(username, question) {
  const response = await fetch(`${API_BASE_URL}/analyze/${encodeURIComponent(username)}/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
  return handleResponse(response)
}
