export async function api(url, method = 'GET', body) {
  const res = await fetch('/api' + url, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : {},
    body: body && JSON.stringify(body),
  })
  const data = await res.json().catch(() => ({}))
  if (res.status === 401 && url !== '/login') window.dispatchEvent(new Event('sesi-habis'))
  if (!res.ok || !data.ok) {
    throw Object.assign(new Error(data.message || data.error || 'Server bermasalah (HTTP ' + res.status + ')'), { status: res.status })
  }
  return data
}
