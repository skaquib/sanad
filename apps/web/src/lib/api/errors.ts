import type { Problem } from "./types";

/** An RFC 9457 problem returned by the API, as a typed Error. */
export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly problem: Partial<Problem>,
  ) {
    super(problem.detail ?? problem.title ?? `HTTP ${status}`);
    this.name = "ApiError";
  }

  get requestId(): string | undefined {
    return this.problem.request_id;
  }
}

/** Unwrap an openapi-fetch result: return data or throw ApiError. */
export function unwrap<T>(result: { data?: T; error?: unknown; response: Response }): T {
  if (result.data !== undefined && result.response.ok) return result.data;
  throw new ApiError(result.response.status, (result.error ?? {}) as Partial<Problem>);
}
