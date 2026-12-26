import { useId, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { getStoredAuth, loginUser, logoutUser } from '../api/authApi'
import { AuthLayout } from '../components/AuthLayout'
import { FormField } from '../components/FormField'
import { PasswordField } from '../components/PasswordField'

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function validateField(name, value) {
  if (name === 'email') {
    const trimmed = value.trim()
    if (!trimmed) return 'Enter your email address.'
    if (!EMAIL_REGEX.test(trimmed)) return 'Enter an email address in the format you@example.com.'
  }
  if (name === 'password') {
    if (!value) return 'Enter your password.'
  }
  return ''
}

export function LoginPage() {
  const headingId = useId()
  const formRef = useRef(null)
  const location = useLocation()

  const [auth, setAuth] = useState(() => getStoredAuth())
  const [values, setValues] = useState({ email: '', password: '' })
  const [errors, setErrors] = useState({})
  const [statusMessage, setStatusMessage] = useState(
    location.state?.notice ? { type: 'success', text: location.state.notice } : null
  )
  const [submitting, setSubmitting] = useState(false)

  function focusFirstError(nextErrors) {
    requestAnimationFrame(() => {
      const firstKey = Object.keys(nextErrors).find((k) => nextErrors[k])
      if (!firstKey || !formRef.current) return
      const el = formRef.current.querySelector(`[name="${firstKey}"]`)
      el?.focus()
    })
  }

  function handleChange(e) {
    const { name, value } = e.target
    setValues((prev) => ({ ...prev, [name]: value }))
    if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: '' }))
    }
    if (statusMessage?.type === 'error') {
      setStatusMessage(null)
    }
  }

  function handleBlur(e) {
    const { name, value } = e.target
    if (!value) return
    const message = validateField(name, value)
    if (message) {
      setErrors((prev) => ({ ...prev, [name]: message }))
    }
  }

  async function handleSubmit(e) {
    e.preventDefault()
    const nextErrors = {
      email: validateField('email', values.email),
      password: validateField('password', values.password),
    }
    const hasClientErrors = Object.values(nextErrors).some(Boolean)
    if (hasClientErrors) {
      setErrors(nextErrors)
      focusFirstError(nextErrors)
      return
    }

    setSubmitting(true)
    setStatusMessage(null)
    try {
      const session = await loginUser({
        email: values.email.trim(),
        password: values.password,
      })
      setAuth(session)
      setValues({ email: '', password: '' })
      setErrors({})
      setStatusMessage({
        type: 'success',
        text: 'Signed in successfully. JWT tokens are stored for API requests.',
      })
    } catch (err) {
      const apiErrors = err.fieldErrors || {}
      setErrors(apiErrors)
      setStatusMessage({
        type: 'error',
        text: err.message || 'Invalid email or password.',
      })
      if (Object.keys(apiErrors).length > 0) {
        focusFirstError(apiErrors)
      }
    } finally {
      setSubmitting(false)
    }
  }

  async function handleLogout() {
    setSubmitting(true)
    try {
      await logoutUser(auth?.refresh)
      setAuth(null)
      setStatusMessage({ type: 'success', text: 'Signed out and refresh token blacklisted.' })
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      headingId={headingId}
      title="Sign in"
      subtitle="Access your Duck Duck Shop account with your email and password."
    >
      {statusMessage && (
        <div
          className={`status-banner ${statusMessage.type}`}
          role="status"
          aria-live="polite"
        >
          {statusMessage.text}
        </div>
      )}

      {auth?.user ? (
        <div className="session-card">
          <div className="session-meta">
            <div>
              <strong>Signed in as:</strong> {auth.user.email}
            </div>
            <div>
              <strong>Role:</strong>{' '}
              {auth.user.is_vendor ? 'Vendor (also Customer enabled)' : 'Customer'}
            </div>
            <div>
              <strong>JWT claims:</strong>{' '}
              <code>
                is_customer={String(Boolean(auth.user.is_customer))}, is_vendor=
                {String(Boolean(auth.user.is_vendor))}
              </code>
            </div>
          </div>
          <button
            type="button"
            className="secondary-btn"
            onClick={handleLogout}
            disabled={submitting}
          >
            {submitting ? 'Signing out...' : 'Sign out'}
          </button>
        </div>
      ) : (
        <form
          ref={formRef}
          method="post"
          action="/api/login/"
          onSubmit={handleSubmit}
          noValidate
          aria-labelledby={headingId}
        >
          <FormField
            label="Email address"
            name="email"
            type="email"
            value={values.email}
            onChange={handleChange}
            onBlur={handleBlur}
            error={errors.email}
            autoComplete="username"
            spellCheck={false}
            autoCorrect="off"
            autoCapitalize="none"
            enterKeyHint="next"
            placeholder="you@example.com"
            required
          />

          <PasswordField
            label="Password"
            name="password"
            value={values.password}
            onChange={handleChange}
            onBlur={handleBlur}
            error={errors.password}
            autoComplete="current-password"
            enterKeyHint="done"
            required
          />

          <button type="submit" className="submit-btn" disabled={submitting}>
            {submitting ? 'Signing in...' : 'Sign in'}
          </button>
        </form>
      )}

      <div className="auth-footer">
        <span>New to Duck Duck Shop?</span>
        <Link to="/signup">Create an account</Link>
      </div>
    </AuthLayout>
  )
}
