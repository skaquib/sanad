# Contributing to Sanad

This is how work moves from an idea to production. Every change follows the same loop.

## 1. Ticket first

Every change starts as a GitHub issue using the **Feature** or **Bug** template.
The issue has acceptance criteria before anyone writes code.
Issues live on the project board: `Backlog → Ready → In progress → In review → Done`.

## 2. Branch from `main`

Branch names: `<type>/<issue-number>-<short-description>`

```bash
git switch main && git pull
git switch -c feat/42-request-filters
```

Types: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`, `perf`, `ci`.

## 3. Commit with Conventional Commits

```
feat(api): add status filter to list endpoint (#42)
fix(web): correct RTL alignment in requests table (#57)
```

Small commits, each one builds. Never commit `.env` files or secrets.

## 4. Open a Pull Request

- Fill in the PR template completely.
- CI must be green: lint, type-check, tests, image build, security scan.
- At least **one approval** from a CODEOWNER.
- Reviewer uses `docs/engineering/code-review-checklist.md`.

## 5. Squash and merge

`main` has one clean commit per ticket. The branch is deleted after merge.

## 6. Deploy via GitOps

Merging to `main` builds images. Promoting to an environment is a PR to
`infra/argocd/envs/<env>/values.yaml` that bumps the image tag. Argo CD syncs it.

## Local setup

See the root `README.md` → "Run it locally".
