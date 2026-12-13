# Frontend performance

Target: an agent scrolls 10,000 requests smoothly; a manager's dashboard is useful in under
2 seconds on a government laptop over VPN.

## Budgets (checked in CI with Lighthouse, see phase 10)

| Metric | Budget |
| --- | --- |
| LCP (Largest Contentful Paint) | < 2.5 s |
| INP (Interaction to Next Paint) | < 200 ms |
| CLS (Cumulative Layout Shift) | < 0.1 |
| First-load JS per route | < 200 KB gzipped |

## Techniques used, and where

| Technique | Where | Why |
| --- | --- | --- |
| Server Components for first data | `app/[locale]/(app)/page.tsx` | KPIs and chart data arrive in the HTML; no loading spinner on first paint |
| Parallel data fetching | `Promise.all` in dashboard and detail pages | Two 100 ms calls take about 100 ms, not 200 ms |
| React Query cache + `initialData` | `components/Dashboard.tsx` | Server data hydrates the cache; background refresh without layout shift |
| Virtualized rows | `components/RequestsTable.tsx` | DOM holds about 30 rows regardless of data size → constant memory and scroll cost |
| Cursor pagination + infinite scroll | `hooks/useRequests.ts` | Each page is an index range scan on the API side; the UI loads only what's needed |
| Debounced search + `AbortSignal` | `hooks/useDebounced.ts`, `useRequests.ts` | One request per pause in typing; stale requests are cancelled |
| Code-splitting | `next/dynamic` for `TrendChart` | D3 code loads after the KPIs render |
| Modular D3 imports | `d3-scale`, `d3-shape`, `d3-array` only | Smaller bundle than the full `d3` package |
| Throttled live refresh | `hooks/useLiveEvents.ts` | A burst of 100 events triggers one refetch, not 100 |
| Fixed row heights + skeletons | table rows, chart placeholder | Prevents layout shift (CLS) |
| `standalone` output | `next.config.ts` | Small container image, fast cold start |

## How to investigate a slow page

1. Chrome DevTools → **Performance** tab → record the interaction → look for long tasks (> 50 ms).
2. **React DevTools Profiler** → which component re-rendered and why.
3. `ANALYZE=true pnpm build` with `@next/bundle-analyzer` to see what's in each chunk.
4. Check the API side too: the `X-Request-ID` header links a slow browser call to its trace
   in Grafana Tempo (phase 9).
