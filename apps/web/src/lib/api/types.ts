// Friendly aliases over the generated contract types (src/lib/api/schema.d.ts).
// Regenerate after changing contract/openapi.yaml:  pnpm gen:api
import type { components } from "./schema";

type S = components["schemas"];
export type ServiceRequest = S["ServiceRequest"];
export type ServiceRequestCreate = S["ServiceRequestCreate"];
export type ServiceRequestPage = S["ServiceRequestPage"];
export type RequestEvent = S["RequestEvent"];
export type AnalyticsSummary = S["AnalyticsSummary"];
export type AnalyticsTrend = S["AnalyticsTrend"];
export type TrendPoint = S["TrendPoint"];
export type LiveEvent = S["LiveEvent"];
export type Problem = S["Problem"];
export type Status = S["Status"];
export type Priority = S["Priority"];
export type Category = S["Category"];

export const STATUSES: Status[] = ["new", "assigned", "in_progress", "on_hold", "resolved", "closed", "cancelled"];
export const PRIORITIES: Priority[] = ["low", "medium", "high", "critical"];
export const CATEGORIES: Category[] = ["permit", "complaint", "maintenance", "inquiry"];
