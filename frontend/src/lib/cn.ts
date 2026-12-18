import clsx, { type ClassValue } from "clsx";

/** Tiny wrapper so components can compose class names conditionally. */
export function cn(...inputs: ClassValue[]): string {
  return clsx(inputs);
}
