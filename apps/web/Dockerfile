# syntax=docker/dockerfile:1.7
# Build context = repo root (pnpm workspace):  docker build -f apps/web/Dockerfile .

FROM node:22-alpine AS base
RUN corepack enable
WORKDIR /repo

FROM base AS deps
COPY pnpm-lock.yaml pnpm-workspace.yaml package.json ./
COPY apps/web/package.json apps/web/
COPY packages/ui/package.json packages/ui/
RUN --mount=type=cache,id=pnpm,target=/root/.local/share/pnpm/store \
    pnpm install --frozen-lockfile --filter @sanad/web...

FROM deps AS build
COPY packages/ui packages/ui
COPY apps/web apps/web
ENV NEXT_TELEMETRY_DISABLED=1
RUN pnpm --filter @sanad/web build

# Runtime: only the standalone server output, no source, no dev dependencies.
FROM node:22-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
RUN addgroup -S -g 10001 sanad && adduser -S -u 10001 -G sanad sanad
COPY --from=build --chown=sanad:sanad /repo/apps/web/.next/standalone ./
COPY --from=build --chown=sanad:sanad /repo/apps/web/.next/static ./apps/web/.next/static
USER 10001
EXPOSE 3000
CMD ["node", "apps/web/server.js"]
