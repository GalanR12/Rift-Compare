import type { InputHTMLAttributes } from "react";

interface FieldProps extends InputHTMLAttributes<HTMLInputElement> {
  error?: string;
  label: string;
}

export function Field({ error, id, label, ...props }: FieldProps) {
  const errorId = `${id}-error`;
  return (
    <label className="field" htmlFor={id}>
      <span className="field__label">{label}</span>
      <input
        {...props}
        aria-describedby={error ? errorId : undefined}
        aria-invalid={Boolean(error)}
        id={id}
      />
      {error ? (
        <span className="field__error" id={errorId} role="alert">
          {error}
        </span>
      ) : null}
    </label>
  );
}
