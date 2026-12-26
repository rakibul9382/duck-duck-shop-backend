import { useId, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { BUSINESS_CATEGORIES, signupCustomer, signupVendor } from '../api/authApi'
import { AuthLayout } from '../components/AuthLayout'
import { FormField } from '../components/FormField'
import { PasswordField } from '../components/PasswordField'

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

const INITIAL_VALUES = {
  first_name: '',
  last_name: '',
  email: '',
  phone_number: '',
  password: '',
  confirm_password: '',
  business_name: '',
  gst_number: '',
  business_category: '',
  address: '',
  address_proof: null,
}

function validateSignupField(name, value, allValues, role) {
  if (name === 'first_name' && !String(value).trim()) {
    return 'Enter your first name.'
  }
  if (name === 'last_name' && !String(value).trim()) {
    return 'Enter your last name.'
  }
  if (name === 'email') {
    const trimmed = String(value).trim()
    if (!trimmed) return 'Enter your email address.'
    if (!EMAIL_REGEX.test(trimmed)) return 'Enter an email address in the format you@example.com.'
  }
  if (name === 'password') {
    if (!value) return 'Create a password.'
    if (value.length < 8) return 'Use at least 8 characters for your password.'
  }
  if (name === 'confirm_password') {
    if (!value) return 'Confirm your password.'
    if (value !== allValues.password) return 'Confirm password does not match.'
  }
  if (role === 'vendor') {
    if (name === 'business_name' && !String(value).trim()) {
      return 'Enter your business name.'
    }
    if (name === 'gst_number' && !String(value).trim()) {
      return 'Enter your GST number.'
    }
    if (name === 'business_category' && !value) {
      return 'Select a business category.'
    }
    if (name === 'address_proof' && !value) {
      return 'Upload your address proof document or image.'
    }
  }
  return ''
}

export function SignupPage() {
  const headingId = useId()
  const passwordRulesId = useId()
  const fileInputId = useId()
  const fileErrorId = `${fileInputId}-error`
  const formRef = useRef(null)
  const navigate = useNavigate()

  const [role, setRole] = useState('customer')
  const [values, setValues] = useState(INITIAL_VALUES)
  const [errors, setErrors] = useState({})
  const [statusMessage, setStatusMessage] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  function focusFirstError(nextErrors) {
    requestAnimationFrame(() => {
      const firstKey = Object.keys(nextErrors).find((k) => nextErrors[k])
      if (!firstKey || !formRef.current) return
      const el = formRef.current.querySelector(`[name="${firstKey}"]`)
      el?.focus()
    })
  }

  function handleRoleChange(nextRole) {
    setRole(nextRole)
    setErrors({})
    setStatusMessage(null)
  }

  function handleChange(e) {
    const { name, value } = e.target
    setValues((prev) => ({ ...prev, [name]: value }))
    if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: '' }))
    }
  }

  function handleFileChange(e) {
    const file = e.target.files?.[0] || null
    setValues((prev) => ({ ...prev, address_proof: file }))
    if (errors.address_proof) {
      setErrors((prev) => ({ ...prev, address_proof: '' }))
    }
  }

  function handleBlur(e) {
    const { name, value } = e.target
    if (!value && name !== 'confirm_password') return
    const message = validateSignupField(name, value, values, role)
    if (message) {
      setErrors((prev) => ({ ...prev, [name]: message }))
    }
  }

  async function handleSubmit(e) {
    e.preventDefault()

    const fieldsToCheck = [
      'first_name',
      'last_name',
      'email',
      'password',
      'confirm_password',
      ...(role === 'vendor'
        ? ['business_name', 'gst_number', 'business_category', 'address_proof']
        : []),
    ]

    const nextErrors = {}
    for (const field of fieldsToCheck) {
      const err = validateSignupField(field, values[field], values, role)
      if (err) nextErrors[field] = err
    }

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors)
      focusFirstError(nextErrors)
      return
    }

    setSubmitting(true)
    setStatusMessage(null)

    try {
      let response
      if (role === 'customer') {
        response = await signupCustomer({
          first_name: values.first_name.trim(),
          last_name: values.last_name.trim(),
          email: values.email.trim(),
          phone_number: values.phone_number.trim() || undefined,
          password: values.password,
          confirm_password: values.confirm_password,
        })
      } else {
        response = await signupVendor({
          first_name: values.first_name.trim(),
          last_name: values.last_name.trim(),
          email: values.email.trim(),
          phone_number: values.phone_number.trim(),
          password: values.password,
          confirm_password: values.confirm_password,
          business_name: values.business_name.trim(),
          gst_number: values.gst_number.trim(),
          business_category: values.business_category,
          address: values.address.trim(),
          address_proof: values.address_proof,
        })
      }

      const successNote =
        role === 'customer'
          ? `${response.message || 'Account created.'} Check your email for the 6-digit verification OTP, then sign in.`
          : `${response.message || 'Vendor application received.'} Your account is pending admin verification; you can sign in now.`

      navigate('/login', { state: { notice: successNote } })
    } catch (err) {
      const apiErrors = err.fieldErrors || {}
      setErrors(apiErrors)
      setStatusMessage({
        type: 'error',
        text: err.message || 'Registration failed. Please review the highlighted fields.',
      })
      if (Object.keys(apiErrors).length > 0) {
        focusFirstError(apiErrors)
      }
    } finally {
      setSubmitting(false)
    }
  }

  const formAction = role === 'customer' ? '/api/user/signup/' : '/api/vendor/signup/'

  return (
    <AuthLayout
      headingId={headingId}
      title="Create account"
      subtitle="Choose Customer or Vendor to register on Duck Duck Shop."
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

      <fieldset className="role-fieldset">
        <legend>Account type</legend>
        <div className="role-options">
          <label className="role-option">
            <input
              type="radio"
              name="account_role"
              value="customer"
              checked={role === 'customer'}
              onChange={() => handleRoleChange('customer')}
            />
            <span>
              <span className="role-title">Customer</span>
              <span className="role-desc">Browse, cart &amp; place orders</span>
            </span>
          </label>

          <label className="role-option">
            <input
              type="radio"
              name="account_role"
              value="vendor"
              checked={role === 'vendor'}
              onChange={() => handleRoleChange('vendor')}
            />
            <span>
              <span className="role-title">Vendor</span>
              <span className="role-desc">Sell products &amp; manage SKUs</span>
            </span>
          </label>
        </div>
      </fieldset>

      <form
        ref={formRef}
        method="post"
        action={formAction}
        encType={role === 'vendor' ? 'multipart/form-data' : undefined}
        onSubmit={handleSubmit}
        noValidate
        aria-labelledby={headingId}
      >
        <div className="form-grid-2">
          <FormField
            label="First name"
            name="first_name"
            value={values.first_name}
            onChange={handleChange}
            onBlur={handleBlur}
            error={errors.first_name}
            autoComplete="given-name"
            enterKeyHint="next"
            required
          />

          <FormField
            label="Last name"
            name="last_name"
            value={values.last_name}
            onChange={handleChange}
            onBlur={handleBlur}
            error={errors.last_name}
            autoComplete="family-name"
            enterKeyHint="next"
            required
          />
        </div>

        <FormField
          label="Email address"
          name="email"
          type="email"
          value={values.email}
          onChange={handleChange}
          onBlur={handleBlur}
          error={errors.email}
          hint="Format: you@example.com"
          autoComplete="username"
          spellCheck={false}
          autoCorrect="off"
          autoCapitalize="none"
          enterKeyHint="next"
          placeholder="you@example.com"
          required
        />

        <FormField
          label="Phone number"
          name="phone_number"
          type="tel"
          value={values.phone_number}
          onChange={handleChange}
          onBlur={handleBlur}
          error={errors.phone_number}
          hint="Optional — include country code (e.g. +919876543210)"
          autoComplete="tel"
          inputMode="tel"
          enterKeyHint="next"
          placeholder="+919876543210"
        />

        <div>
          <ul id={passwordRulesId} className="rules-list">
            <li>At least 8 characters</li>
            <li>Avoid common passwords or purely numeric passwords</li>
          </ul>

          <PasswordField
            label="Password"
            name="password"
            value={values.password}
            onChange={handleChange}
            onBlur={handleBlur}
            error={errors.password}
            autoComplete="new-password"
            minLength={8}
            enterKeyHint="next"
            describedById={passwordRulesId}
            required
          />
        </div>

        <PasswordField
          label="Confirm password"
          name="confirm_password"
          value={values.confirm_password}
          onChange={handleChange}
          onBlur={handleBlur}
          error={errors.confirm_password}
          autoComplete="new-password"
          enterKeyHint={role === 'vendor' ? 'next' : 'done'}
          required
        />

        {role === 'vendor' && (
          <fieldset className="section-fieldset">
            <legend>Business details</legend>

            <FormField
              label="Business name"
              name="business_name"
              value={values.business_name}
              onChange={handleChange}
              onBlur={handleBlur}
              error={errors.business_name}
              autoComplete="organization"
              enterKeyHint="next"
              required
            />

            <div className="form-grid-2">
              <FormField
                label="GST number"
                name="gst_number"
                value={values.gst_number}
                onChange={handleChange}
                onBlur={handleBlur}
                error={errors.gst_number}
                spellCheck={false}
                autoCorrect="off"
                autoCapitalize="characters"
                enterKeyHint="next"
                required
              />

              <FormField
                as="select"
                label="Business category"
                name="business_category"
                value={values.business_category}
                onChange={handleChange}
                onBlur={handleBlur}
                error={errors.business_category}
                required
              >
                <option value="">Select category...</option>
                {BUSINESS_CATEGORIES.map((cat) => (
                  <option key={cat.value} value={cat.value}>
                    {cat.label}
                  </option>
                ))}
              </FormField>
            </div>

            <FormField
              as="textarea"
              label="Business address"
              name="address"
              value={values.address}
              onChange={handleChange}
              onBlur={handleBlur}
              error={errors.address}
              autoComplete="street-address"
              placeholder="Street, city, state, postal code"
            />

            <div className="form-field">
              <label className="field-label" htmlFor={fileInputId}>
                <span>Address proof</span>
                <span className="required-mark" aria-hidden="true">
                  *
                </span>
              </label>
              <span id={`${fileInputId}-hint`} className="field-hint">
                Upload a utility bill, business license, or PDF/image proof.
              </span>
              <input
                id={fileInputId}
                name="address_proof"
                type="file"
                accept="image/*,.pdf"
                required
                onChange={handleFileChange}
                aria-invalid={errors.address_proof ? 'true' : 'false'}
                aria-describedby={
                  errors.address_proof
                    ? `${fileInputId}-hint ${fileErrorId}`
                    : `${fileInputId}-hint`
                }
                className={`field-control${errors.address_proof ? ' is-error' : ''}`}
              />
              {errors.address_proof && (
                <p id={fileErrorId} className="field-error">
                  <span role="img" aria-label="Error">
                    !
                  </span>
                  <span>{errors.address_proof}</span>
                </p>
              )}
            </div>
          </fieldset>
        )}

        <button type="submit" className="submit-btn" disabled={submitting}>
          {submitting
            ? 'Creating account...'
            : role === 'vendor'
              ? 'Submit vendor application'
              : 'Create customer account'}
        </button>
      </form>

      <div className="auth-footer">
        <span>Already have an account?</span>
        <Link to="/login">Sign in instead</Link>
      </div>
    </AuthLayout>
  )
}
