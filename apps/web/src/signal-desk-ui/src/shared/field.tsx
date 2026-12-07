import { createContext } from 'react';
import type { ReactNode } from 'react';

/** Set by field-level parts (a form row): a spot drawing inside one draws nothing. Kept apart from the drawings so a form does not load them. */
export const FieldLevelContext = createContext(false);

/**
 * Marks its children as field level, where spot drawings never appear. FormRow uses it.
 * @board IlEmpty
 */
export function FieldLevel({ children }: { children: ReactNode }) {
  return <FieldLevelContext.Provider value>{children}</FieldLevelContext.Provider>;
}
