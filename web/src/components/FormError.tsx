import type { ReactNode } from 'react'

interface FormErrorProps {
  id?: string
  children: ReactNode
}

export default function FormError({ id, children }: FormErrorProps) {
  return (
    <p id={id} role="alert" className="form-error">
      <span aria-hidden="true">* </span>
      {children}
    </p>
  )
}