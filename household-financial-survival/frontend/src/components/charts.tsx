import { Bar, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { compact, money } from "../format";
import { useStore } from "../state";

// Categorical colours, checked for colour-vision deficiencies.
export const SCENARIO = { A: "#2a78d6", B: "#eb6834", C: "#4a3aa7" } as const;
export const PALETTE = ["#2a78d6", "#1baf7a", "#eb6834", "#4a3aa7", "#e34948", "#eda100"];

export interface SeriesDef { name: string; values: number[]; color: string; dash?: string; type?: "line" | "bar" }

export function Chart({ title, series, start = 0, stacked = false }: { title: string; series: SeriesDef[]; start?: number; stacked?: boolean }) {
  const { t, lang } = useStore();
  const length = Math.max(0, ...series.map((s) => s.values.length));
  const rows = Array.from({ length }, (_, i) => Object.fromEntries([["month", i + start], ...series.map((s, j) => [`s${j}`, s.values[i] ?? null])]));
  return (
    <figure className="chart">
      <figcaption>
        <h2>{title}</h2>
        <ul className="legend">
          {series.map((s) => (
            <li key={s.name}>
              <svg width="18" height="10" aria-hidden="true">
                {s.type === "bar" ? <rect x="4" width="10" height="10" rx="3" fill={s.color} /> : <line x1="0" y1="5" x2="18" y2="5" stroke={s.color} strokeWidth="2.5" strokeDasharray={s.dash} />}
              </svg>
              {s.name}
            </li>
          ))}
        </ul>
      </figcaption>
      <div className="plot">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={rows} margin={{ top: 8, right: 8, left: 0, bottom: 0 }} barCategoryGap="28%">
            <CartesianGrid stroke="#eceef3" vertical={false} />
            <XAxis dataKey="month" tickLine={false} axisLine={{ stroke: "#d5d9e2" }} tickMargin={8} minTickGap={8} />
            <YAxis tickFormatter={(v: number) => compact(v, lang)} tickLine={false} axisLine={false} width={52} />
            <Tooltip
              formatter={(value) => money(Number(value))}
              labelFormatter={(month) => `${t("month")} ${month}`}
              cursor={{ stroke: "#98a2b3", fill: "#f2f4f7" }}
            />
            {series.map((s, j) =>
              s.type === "bar" ? (
                <Bar key={j} dataKey={`s${j}`} name={s.name} fill={s.color} stackId={stacked ? "a" : undefined} isAnimationActive={false} stroke="#fff" strokeWidth={1} />
              ) : (
                <Line key={j} dataKey={`s${j}`} name={s.name} stroke={s.color} strokeWidth={2.25} strokeDasharray={s.dash} dot={false} activeDot={{ r: 5, stroke: "#fff", strokeWidth: 2 }} isAnimationActive={false} />
              ),
            )}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}

/** Grouped horizontal bars with their values written out. */
export function CompareBars({ groups, names, colors }: { groups: { label: string; values: number[] }[]; names: string[]; colors: string[] }) {
  const { t } = useStore();
  const max = Math.max(1, ...groups.flatMap((g) => g.values));
  return (
    <div className="compare">
      {groups.map((g) => (
        <div key={g.label} className="compare-group">
          <h3>{g.label}</h3>
          {g.values.every((v) => Math.round(v) === 0) ? <p className="hint">{t("zero_all")}</p> : g.values.map((v, i) => (
            <div key={i} className="compare-row">
              <span className="swatch" style={{ background: colors[i] }} />
              <span className="compare-name">{names[i]}</span>
              <div className="compare-track"><i style={{ width: `${(v / max) * 100}%`, background: colors[i] }} /></div>
              <span className="compare-value">{money(v)}</span>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}
