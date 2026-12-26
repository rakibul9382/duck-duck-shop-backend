import { useId } from 'react'

export function FormField({
  label,
  name,
  type = 'text',
  value,
  onChange,
  onBlur,
  error,
  hint,
  required = false,
  autoComplete,
  inputMode,
  enterKeyHint,
  spellCheck,
  autoCorrect,
  autoCapitalize,
  placeholder,
  as = 'input',
  children,
  ...rest
}) {
  const id = useId()
  const hintId = hint ? `${id}-hint` : undefined
  const errorId = `${id}-error`
  const hasError = Boolean(error)

  const describedBy = [hintId, hasError ? errorId : undefined].filter(Boolean).join(' ') || undefined

  const sharedProps = {
    id,
    name,
    required,
    'aria-invalid': hasError ? 'true' : 'false',
    'aria-describedby': describedBy,
    'data-error': errorId,
    className: `field-control${hasError ? ' is-error' : ''}`,
    ...rest,
  }

  return (
    <div className="form-field">
      <label className="field-label" htmlFor={id}>
        <span>{label}</span>
        {required && (
          <span className="required-mark" aria-hidden="true">
            *
          </span>
        )}
      </label>

      {hint && (
        <span id={hintId} className="field-hint">
          {hint}
        </span>
      )}

      {as === 'select' ? (
        <select
          {...sharedProps}
          value={value}
          onChange={onChange}
          onBlur={onBlur}
          autoComplete={autoComplete}
        >
          {children}
        </select>
      ) : as === 'textarea' ? (
        <textarea
          {...sharedProps}
          value={value}
          onChange={onChange}
          onBlur={onBlur}
          autoComplete={autoComplete}
          placeholder={placeholder}
          rows={3}
        />
      ) : (
        <input
          {...sharedProps}
          type={type}
          value={value}
          onChange={onChange}
          onBlur={onBlur}
          autoComplete={autoComplete}
          inputMode={inputMode}
          enterKeyHint={enterKeyHint}
          spellCheck={spellCheck}
          autoCorrect={autoCorrect}
          autoCapitalize={autoCapitalize}
          placeholder={placeholder}
        />
      )}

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
