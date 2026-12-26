const TOKEN_STORAGE_KEY = 'dds_tokens'

export const BUSINESS_CATEGORIES = [
  { value: 'ELECTRONICS', label: 'Electronics' },
  { value: 'FASHION', label: 'Fashion & Apparel' },
  { value: 'HOME', label: 'Home & Kitchen' },
  { value: 'BEAUTY', label: 'Beauty & Personal Care' },
  { value: 'GROCERY', label: 'Grocery & Food' },
  { value: 'SPORTS', label: 'Sports & Fitness' },
  { value: 'BOOKS', label: 'Books & Stationery' },
  { value: 'TOYS', label: 'Toys & Games' },
  { value: 'JEWELRY', label: 'Jewelry & Accessories' },
  { value: 'AUTOMOTIVE', label: 'Automotive' },
  { value: 'PET', label: 'Pet Supplies' },
  { value: 'HEALTH', label: 'Health & Wellness' },
  { value: 'BABY', label: 'Baby Products' },
  { value: 'FURNITURE', label: 'Furniture' },
  { value: 'OTHER', label: 'Other' },
]

/**
 * Normalize DRF validation errors into a field-keyed map and a top-level message.
 */
export function parseApiError(payload, fallbackMessage) {
  const fieldErrors = {}
  const rawErrors = payload?.errors && typeof payload.errors === 'object'
    ? payload.errors
    : payload

  if (rawErrors && typeof rawErrors === 'object') {
    for (const [key, value] of Object.entries(rawErrors)) {
      if (key === 'message' || key === 'detail' || key === 'non_field_errors') continue
      if (Array.isArray(value) && value.length > 0) {
        fieldErrors[key] = String(value[0])
      } else if (typeof value === 'string') {
        fieldErrors[key] = value
      }
    }
  }

  let message = fallbackMessage
  if (typeof payload?.detail === 'string') {
    message = payload.detail
  } else if (Array.isArray(rawErrors?.non_field_errors) && rawErrors.non_field_errors[0]) {
    message = String(rawErrors.non_field_errors[0])
  } else if (typeof payload?.message === 'string' && Object.keys(fieldErrors).length === 0) {
    message = payload.message
  } else if (typeof payload?.message === 'string') {
    message = payload.message
  }

  return { message, fieldErrors }
}

export function decodeJwtPayload(token) {
  try {
    const [, payloadPart] = token.split('.')
    if (!payloadPart) return null
    const base64 = payloadPart.replace(/-/g, '+').replace(/_/g, '/')
    const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), '=')
    return JSON.parse(atob(padded))
  } catch {
    return null
  }
}

export function getStoredAuth() {
  try {
    const raw = localStorage.getItem(TOKEN_STORAGE_KEY)
    if (!raw) return null
    const tokens = JSON.parse(raw)
    if (!tokens?.access) return null
    return {
      ...tokens,
      user: decodeJwtPayload(tokens.access),
    }
  } catch {
    return null
  }
}

export function saveAuthTokens(tokens) {
  localStorage.setItem(TOKEN_STORAGE_KEY, JSON.stringify(tokens))
}

export function clearAuthTokens() {
  localStorage.removeItem(TOKEN_STORAGE_KEY)
}

async function postJson(url, body) {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const parsed = parseApiError(data, 'Request failed. Please check your inputs.')
    const err = new Error(parsed.message)
    err.fieldErrors = parsed.fieldErrors
    err.status = response.status
    throw err
  }
  return data
}

export async function loginUser({ email, password }) {
  const data = await postJson('/api/login/', { email, password })
  saveAuthTokens(data)
  return {
    ...data,
    user: decodeJwtPayload(data.access),
  }
}

export async function logoutUser(refreshToken) {
  try {
    if (refreshToken) {
      await postJson('/api/logout/', { refresh: refreshToken })
    }
  } finally {
    clearAuthTokens()
  }
}

export async function signupCustomer(payload) {
  return postJson('/api/user/signup/', payload)
}

export async function signupVendor(fields) {
  const formData = new FormData()
  for (const [key, value] of Object.entries(fields)) {
    if (value !== undefined && value !== null && value !== '') {
      formData.append(key, value)
    }
  }

  const response = await fetch('/api/vendor/signup/', {
    method: 'POST',
    body: formData,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const parsed = parseApiError(data, 'Vendor registration failed. Please check your inputs.')
    const err = new Error(parsed.message)
    err.fieldErrors = parsed.fieldErrors
    err.status = response.status
    throw err
  }
  return data
}
