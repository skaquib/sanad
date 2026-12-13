# Internationalisation, RTL and accessibility

Sanad ships in **English and Arabic** and targets **WCAG 2.1 AA**. These are product
requirements, not polish: government customers test them before go-live.

## 1. How i18n works

| Piece | File | What it does |
| --- | --- | --- |
| Locales + direction | `apps/web/src/i18n/routing.ts` | `["en","ar"]`, `directionOf(locale)` |
| Language detection | `apps/web/src/proxy.ts` | `/` → `/en` or `/ar` from the `Accept-Language` header or cookie |
| Messages | `apps/web/src/messages/{en,ar}.json` | All UI text. ICU syntax for plurals and placeholders |
| Formatting | `apps/web/src/lib/format.ts` | Dates/numbers via `Intl`, time zone `Asia/Dubai` |
| Parity test | `apps/web/src/messages/messages.test.ts` | CI fails if a key or `{placeholder}` is missing in either language |

**Rules**

- No hard-coded user-facing strings in components. Every string goes through `t("...")`.
- Arabic has **six plural forms** (zero, one, two, few, many, other). Always use ICU `plural`,
  never `count === 1 ? ... : ...`.
- Don't concatenate translated fragments (`t("a") + name + t("b")`). Word order differs
  between languages; use one message with placeholders instead.

## 2. How RTL works

`<html lang="ar" dir="rtl">` is set in `app/[locale]/layout.tsx`. The browser then mirrors
the layout. For that to work, our CSS must say **start/end**, never **left/right**:

| Don't | Do (logical) | Tailwind |
| --- | --- | --- |
| `margin-left` | `margin-inline-start` | `ms-2` |
| `padding-right` | `padding-inline-end` | `pe-4` |
| `left: 0` | `inset-inline-start: 0` | `start-0` |
| `text-align: left` | `text-align: start` | `text-start` |
| `border-left` | `border-inline-start` | `border-s` |

Other RTL details handled in the code:

- **Directional icons** (back arrows, chevrons) are flipped with `rtl:rotate-180`.
  Non-directional icons (search, bell) are never flipped.
- **Mixed-direction text**: reference codes like `SR-2026-000123` and email addresses are
  wrapped in `<bdi>` / `dir="ltr"` so the browser's bidi algorithm doesn't reorder the dashes.
- **Charts**: the time axis runs right-to-left in Arabic (`TrendChart` flips the x-scale range).
- **Numbers**: we use Latin digits in Arabic (`ar-AE-u-nu-latn`), matching UAE government
  portals. Switch to `nu-arab` for Arabic-Indic digits if a customer requires it.
- **Fonts**: the system font stack includes Arabic-capable fonts. No Google Fonts or CDN:
  air-gapped installs can't reach them.

## 3. Accessibility (WCAG 2.1 AA) checklist

| Criterion | How Sanad meets it |
| --- | --- |
| 1.1.1 Non-text content | Charts have a text summary and a "show as table" fallback |
| 1.3.1 Info and relationships | Real `<table>`, `<th scope>`, `<caption>`, `<dl>` for KPIs, `<label for>` on every input |
| 1.4.1 Use of colour | Status/priority badges always contain text; error fields use `aria-invalid` + message |
| 1.4.3 Contrast | Design tokens in `packages/ui/src/theme.css` documented with contrast ratios (≥ 4.5:1) |
| 1.4.10 Reflow | Layout works at 320 px width / 400% zoom (grid collapses, table scrolls) |
| 2.1.1 Keyboard | Everything is a native button/link/input; no `div onClick` (lint rule enforces it) |
| 2.4.1 Bypass blocks | "Skip to main content" link is the first Tab stop |
| 2.4.3 Focus order / 2.4.7 Focus visible | DOM order = visual order; 3 px brand-colour focus ring |
| 3.1.1 / 3.1.2 Language | `<html lang>`; the language switcher link has its own `lang` |
| 3.3.1 / 3.3.3 Error identification and suggestion | Error summary gets focus; each field names its error |
| 4.1.2 Name, role, value | `aria-current="page"` on nav, `aria-busy` on loading buttons |
| 4.1.3 Status messages | `aria-live` regions for result counts, live feed and action errors |

**Automated checks**

- `eslint-plugin-jsx-a11y` (strict in the design system) fails the build on common mistakes.
- Playwright + axe-core (`apps/web/e2e/a11y.spec.ts`) scans every page in **both** languages in CI.

**Manual checks before each release** (automation catches roughly 40% of issues):

1. Keyboard only: complete "create request → assign → resolve" without a mouse.
2. Screen reader: NVDA + Firefox (Windows) and VoiceOver + Safari (macOS), in Arabic and English.
3. Zoom to 200% and 400%: nothing overlaps or gets cut off.
4. Windows High Contrast mode: focus ring and borders still visible.
