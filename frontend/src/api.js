async function request(path, options = {}) {
  const response = await fetch(`/api${path}`, options)
  const body = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = body?.detail
    const error = new Error(
      typeof detail === 'string' ? detail : `The API answered with ${response.status}`,
    )
    error.body = body
    throw error
  }
  return body
}

const post = (path, data) =>
  request(path, {
    method: 'POST',
    ...(data && {
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }),
  })

export const getConfig = () => request('/config')
export const listIncidents = () => request('/incidents')
export const analyze = (id) => post(`/incidents/${id}/analyze`)
export const decide = (id, approved) => post(`/incidents/${id}/decision`, { approved })
export const resolve = (id) => post(`/incidents/${id}/resolve`)

// These endpoints always fail. The 500 response has the ID of the incident.
export async function triggerError(name) {
  try {
    await post(`/errors/${name}`)
  } catch (error) {
    if (error.body?.incident_id) return error.body.incident_id
    throw error
  }
}
