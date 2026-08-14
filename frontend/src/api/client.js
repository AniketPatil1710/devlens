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
  const response = await fetch(`/api/analyze/${encodeURIComponent(username)}`)
  return handleResponse(response)
}

export async function askQuestion(username, question) {
  const response = await fetch(`/api/analyze/${encodeURIComponent(username)}/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
  return handleResponse(response)
}
