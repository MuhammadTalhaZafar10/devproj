import { HttpErrorResponse } from '@angular/common/http';

export interface ApiProblem {
  /** True when no API answered at all (static hosting, backend down, gateway error). */
  unreachable: boolean;
  message: string;
}

export const UNREACHABLE_MESSAGE =
  'Backend not reachable. This page needs the API, which is not available on this site right now.';

/** Turns any HTTP failure into text for the user, using the API's {"error": "..."} body when present. */
export function describeError(err: unknown): ApiProblem {
  if (err instanceof HttpErrorResponse) {
    const apiMessage = typeof err.error === 'object' && err.error !== null ? (err.error as { error?: unknown }).error : null;
    if (typeof apiMessage === 'string' && apiMessage) {
      return { unreachable: false, message: apiMessage };
    }
    if ([0, 404, 502, 503, 504].includes(err.status)) {
      return { unreachable: true, message: UNREACHABLE_MESSAGE };
    }
    return { unreachable: false, message: `The request failed (${err.status}).` };
  }
  return { unreachable: false, message: 'Something went wrong. Please try again.' };
}
