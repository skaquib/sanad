import type { Status } from "./api/types";

/**
 * Mirrors services/api/app/domain/state_machine.py so the UI only offers valid actions.
 * The API is still the authority: it rejects invalid transitions with 409.
 */
export const NEXT_STATUSES: Record<Status, Status[]> = {
  new: ["assigned", "cancelled"],
  assigned: ["in_progress", "cancelled"],
  in_progress: ["on_hold", "resolved"],
  on_hold: ["in_progress"],
  resolved: ["closed", "in_progress"],
  closed: [],
  cancelled: [],
};

export const OPEN_STATUSES: Status[] = ["new", "assigned", "in_progress", "on_hold"];
