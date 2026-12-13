"use client";

/**
 * 30-day trend chart. Pattern: D3 does the MATH (scales, line paths, ticks), React renders
 * the SVG. React stays in charge of the DOM, so no fighting between D3 and React updates.
 */
import { extent, max } from "d3-array";
import { scaleLinear, scaleTime } from "d3-scale";
import { curveMonotoneX, line } from "d3-shape";
import { useLocale, useTranslations } from "next-intl";
import { useId, useMemo } from "react";
import { useElementWidth } from "@/hooks/useElementWidth";
import { directionOf } from "@/i18n/routing";
import type { TrendPoint } from "@/lib/api/types";
import { formatNumber, formatShortDate } from "@/lib/format";

const HEIGHT = 260;
// In RTL the value axis sits on the right, so the margins swap sides.
const MARGIN_LTR = { top: 16, right: 48, bottom: 28, left: 44 };
const MARGIN_RTL = { top: 16, right: 44, bottom: 28, left: 48 };

// Colour + dash pattern, so series are distinguishable without colour vision (WCAG 1.4.1).
const SERIES = [
  { key: "created", color: "#1b467f", dash: undefined },
  { key: "resolved", color: "#0b6b5a", dash: "6 3" },
  { key: "breached", color: "#a61b1b", dash: "2 3" },
] as const;

type SeriesKey = (typeof SERIES)[number]["key"];

export function TrendChart({ points }: { points: TrendPoint[] }) {
  const t = useTranslations();
  const locale = useLocale();
  const rtl = directionOf(locale) === "rtl";
  const { ref, width } = useElementWidth<HTMLDivElement>();
  const titleId = useId();
  const descId = useId();

  const M = rtl ? MARGIN_RTL : MARGIN_LTR;

  const chart = useMemo(() => {
    const M = rtl ? MARGIN_RTL : MARGIN_LTR;
    const data = points.map((p) => ({ ...p, d: new Date(p.date) }));
    const innerW = width - M.left - M.right;
    const [d0, d1] = extent(data, (p) => p.d) as [Date, Date];
    // In Arabic, time flows right → left: the newest day sits on the left.
    const x = scaleTime().domain([d0 ?? new Date(), d1 ?? new Date()]).range(rtl ? [innerW, 0] : [0, innerW]);
    const yMax = max(data, (p) => Math.max(p.created, p.resolved, p.breached)) ?? 0;
    const y = scaleLinear().domain([0, Math.max(5, yMax)]).nice().range([HEIGHT - M.top - M.bottom, 0]);
    const paths = SERIES.map((s) => ({
      ...s,
      d:
        line<(typeof data)[number]>()
          .x((p) => x(p.d))
          .y((p) => y(p[s.key as SeriesKey]))
          .curve(curveMonotoneX)(data) ?? "",
    }));
    return { x, y, paths, data };
  }, [points, width, rtl]);

  const totals = Object.fromEntries(
    SERIES.map((s) => [s.key, points.reduce((sum, p) => sum + p[s.key], 0)]),
  ) as Record<SeriesKey, number>;

  return (
    <figure className="space-y-3">
      <figcaption className="flex flex-wrap items-baseline justify-between gap-2">
        <span className="font-semibold">{t("dashboard.trendTitle")}</span>
        <ul className="flex flex-wrap gap-4 text-xs" aria-hidden="true">
          {SERIES.map((s) => (
            <li key={s.key} className="flex items-center gap-1">
              <svg width="20" height="6"><line x1="0" x2="20" y1="3" y2="3" stroke={s.color} strokeWidth="2" strokeDasharray={s.dash} /></svg>
              {t(`chart.${s.key}`)}
            </li>
          ))}
        </ul>
      </figcaption>

      <div ref={ref}>
        <svg width={width} height={HEIGHT} role="img" aria-labelledby={`${titleId} ${descId}`}>
          <title id={titleId}>{t("dashboard.trendTitle")}</title>
          <desc id={descId}>
            {t("dashboard.trendDescription")}.{" "}
            {SERIES.map((s) => `${t(`chart.${s.key}`)}: ${formatNumber(totals[s.key], locale)}`).join(", ")}
          </desc>
          <g transform={`translate(${M.left},${M.top})`}>
            {chart.y.ticks(5).map((tick) => (
              <g key={tick} transform={`translate(0,${chart.y(tick)})`}>
                <line x2={width - M.left - M.right} stroke="#e5e7eb" />
                <text
                  x={rtl ? width - M.left - M.right + 8 : -8}
                  dy="0.32em"
                  textAnchor={rtl ? "start" : "end"}
                  className="fill-ink-muted text-[11px]"
                >
                  {formatNumber(tick, locale)}
                </text>
              </g>
            ))}
            {chart.x.ticks(Math.max(2, Math.floor(width / 110))).map((tick) => (
              <text
                key={tick.toISOString()}
                x={chart.x(tick)}
                y={HEIGHT - M.top - M.bottom + 18}
                textAnchor="middle"
                className="fill-ink-muted text-[11px]"
              >
                {formatShortDate(tick, locale)}
              </text>
            ))}
            {chart.paths.map((p) => (
              <path key={p.key} d={p.d} fill="none" stroke={p.color} strokeWidth={2} strokeDasharray={p.dash} />
            ))}
          </g>
        </svg>
      </div>

      {/* Text alternative: the same data as a real table, for screen readers and copy/paste. */}
      <details className="text-sm">
        <summary className="cursor-pointer text-brand-700">{t("chart.tableFallback")}</summary>
        <table className="mt-2 w-full text-start">
          <thead>
            <tr>
              <th scope="col" className="text-start">{t("requests.columns.created")}</th>
              {SERIES.map((s) => <th key={s.key} scope="col" className="text-start">{t(`chart.${s.key}`)}</th>)}
            </tr>
          </thead>
          <tbody>
            {points.map((p) => (
              <tr key={p.date}>
                <th scope="row" className="text-start font-normal">{formatShortDate(p.date, locale)}</th>
                <td>{p.created}</td>
                <td>{p.resolved}</td>
                <td>{p.breached}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}
