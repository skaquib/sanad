import type { ServiceRequestCreate } from "./api/types";

export type FieldErrors = Partial<Record<keyof ServiceRequestCreate, "required" | "tooShort" | "invalidEmail">>;

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/**
 * Client-side validation mirrors the contract's constraints for fast feedback.
 * The API validates again: never trust the client.
 */
export function validateCreate(input: ServiceRequestCreate): FieldErrors {
  const errors: FieldErrors = {};
  if (!input.title.trim()) errors.title = "required";
  else if (input.title.trim().length < 3) errors.title = "tooShort";
  if (!input.requester_name.trim()) errors.requester_name = "required";
  if (!input.requester_email.trim()) errors.requester_email = "required";
  else if (!EMAIL.test(input.requester_email)) errors.requester_email = "invalidEmail";
  return errors;
}
