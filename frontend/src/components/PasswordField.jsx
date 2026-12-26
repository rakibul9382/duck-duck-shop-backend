import { useId, useState } from 'react'

export function PasswordField({
  label,
  name,
  value,
  onChange,
  onBlur,
  error,
  hint,
  autoComplete,
  enterKeyHint = 'done',
  required = true,
  minLength,
  describedById,
}) {
  const [visible, setVisible] = useState(false)
  const id = useId()
  const hintId = hint ? `${id}-hint` : undefined
  const errorId = `${id}-error`
  const warningId = `${id}-warning`
  const hasError = Boolean(error)

  const describedBy =
    [describedById, hintId, hasError ? errorId : undefined].filter(Boolean).join(' ') || undefined

  return (
    <div className="form-field">
      <div className="password-header">
        <label className="field-label" htmlFor={id}>
          <span>{label}</span>
          {required && (
            <span className="required-mark" aria-hidden="true">
              *
            </span>
          )}
        </label>
        <button
          type="button"
          className="toggle-password-btn"
          aria-pressed={visible}
          aria-label={visible ? `Hide ${label.toLowerCase()}` : `Show ${label.toLowerCase()}`}
          aria-describedby={warningId}
          onClick={() => setVisible((prev) => !prev)}
        >
          {visible ? 'Hide' : 'Show'}
        </button>
        <span id={warningId} className="visually-hidden">
          Warning: this will display your password on the screen.
        </span>
      </div>

      {hint && (
        <span id={hintId} className="field-hint">
          {hint}
        </span>
      )}

      <input
        id={id}
        name={name}
        type={visible ? 'text' : 'password'}
        value={value}
        onChange={onChange}
        onBlur={onBlur}
        autoComplete={autoComplete}
        enterKeyHint={enterKeyHint}
        required={required}
        minLength={minLength}
        spellCheck={false}
        autoCorrect="off"
        autoCapitalize="none"
        aria-invalid={hasError ? 'true' : 'false'}
        aria-describedby={describedBy}
        className={`field-control${hasError ? ' is-error' : ''}`}
      />

      {hasError && (
        <p id={errorId} className="field-error">
          <span role="img" aria-label="Error">
            !
          </span>
          <span>{error}</span>
        </p>
      )}
    </div>
  )
}
