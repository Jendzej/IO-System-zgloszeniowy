const TOKEN_KEY = 'helpdesk_token'

export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const setToken = (t) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY))

const FIELD_LABELS = {
  title: 'Tytuł',
  description: 'Opis',
  category_id: 'Kategoria',
  body: 'Treść',
  comment: 'Komentarz',
  resolution: 'Rozwiązanie',
  email: 'Adres e-mail',
  code: 'Kod',
}

function translateValidation(detail) {
  return detail
    .map((d) => {
      const field = FIELD_LABELS[d.loc?.[d.loc.length - 1]] || d.loc?.[d.loc.length - 1] || 'Pole'
      switch (d.type) {
        case 'string_too_short':
          return `${field}: za krótkie (min. ${d.ctx?.min_length} znaków).`
        case 'string_too_long':
          return `${field}: za długie (maks. ${d.ctx?.max_length} znaków).`
        case 'missing':
          return `${field}: pole wymagane.`
        case 'value_error':
          return `${field}: nieprawidłowa wartość.`
        default:
          return `${field}: nieprawidłowa wartość.`
      }
    })
    .join(' ')
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

export async function api(path, { method = 'GET', body } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  let res
  try {
    res = await fetch(`/api${path}`, { method, headers, body: body ? JSON.stringify(body) : undefined })
  } catch {
    throw new ApiError('Brak połączenia z serwerem.', 0)
  }
  if (res.status === 401 && token) {
    setToken(null)
    window.dispatchEvent(new Event('helpdesk:logout'))
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null)
  if (!res.ok) {
    let msg = 'Wystąpił błąd.'
    if (Array.isArray(data?.detail)) msg = translateValidation(data.detail)
    else if (data?.detail) msg = data.detail
    throw new ApiError(msg, res.status)
  }
  return data
}

const dtf = new Intl.DateTimeFormat('pl-PL', { dateStyle: 'short', timeStyle: 'short' })
export const fmtDate = (v) => (v ? dtf.format(new Date(v)) : '—')

export function timeAgo(v) {
  if (!v) return ''
  const s = (Date.now() - new Date(v).getTime()) / 1000
  if (s < 60) return 'przed chwilą'
  if (s < 3600) return `${Math.floor(s / 60)} min temu`
  if (s < 86400) return `${Math.floor(s / 3600)} godz. temu`
  const d = Math.floor(s / 86400)
  return d === 1 ? 'wczoraj' : `${d} dni temu`
}
