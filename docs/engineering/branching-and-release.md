# Branching and releases

## Trunk-based development

- `main` is always releasable. Short-lived branches (< 2 days), squash-merged.
- Unfinished features hide behind a **feature flag** (config value), not a long-lived branch.
- Every merge to `main` produces images tagged with the git SHA (CI).

## Environments

| Env | What runs there | How it gets there |
| --- | --- | --- |
| local | your branch | `make api web worker` |
| staging | a SHA from main | `promote` workflow → PR → Argo CD |
| prod (SaaS) | a SHA verified on staging | `promote` workflow → PR with 2 approvals → Argo CD |
| on-prem customers | a versioned release `vX.Y.Z` | `release` workflow → air-gap bundle → customer runs `upgrade.sh` |

## Versioning (SemVer)

`MAJOR.MINOR.PATCH`: on-prem customers depend on it.

- PATCH: bug fixes only, no migrations.
- MINOR: features, backwards-compatible migrations.
- MAJOR: breaking API/config changes (announced one minor release in advance).

Release notes are generated from Conventional Commit messages (`feat:`, `fix:`).

## Hotfix for an on-prem customer

1. Fix on `main` first (with a test).
2. `git switch -c release/1.4 v1.4.0` (if it doesn't exist), cherry-pick the fix.
3. Tag `v1.4.1` on that branch → `release` workflow builds a new bundle.
4. Never ship a customer a build that isn't from a tag.
