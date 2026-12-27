import { AlertTriangle, Check, CircleAlert, Info, Minus, Plus } from "lucide-react";
import { useId, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { money } from "../format";
import { useStore } from "../state";

export function Panel({ title, action, children, className = "", flush = false }: {
  title?: string; action?: ReactNode; children: ReactNode; className?: string; flush?: boolean;
}) {
  return (
    <section className={`panel ${flush ? "flush" : ""} ${className}`}>
      {(title || action) && (
        <header className="panel-head">
          {title && <h2>{title}</h2>}
          {action}
        </header>
      )}
      {children}
    </section>
  );
}

export function Stat({ label, value, sub, tone = "", hint }: { label: string; value: string; sub?: string; tone?: "" | "good" | "bad"; hint?: string }) {
  return (
    <div className={`stat ${tone}`} title={hint}>
      <span className="stat-label">{label}</span>
      <span className="stat-value">{value}</span>
      {sub && <span className="stat-sub">{sub}</span>}
    </div>
  );
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: (id: string) => ReactNode }) {
  const id = useId();
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children(id)}
      {hint && <p className="hint">{hint}</p>}
    </div>
  );
}

const group = (digits: string) => digits.replace(/\B(?=(\d{3})+(?!\d))/g, " ");

/** Whole UZS amounts, grouped while typing; the caret stays with its digit. */
export function AmountInput({ id, value, onChange, label }: { id?: string; value: number; onChange: (v: number) => void; label?: string }) {
  const { t } = useStore();
  const ref = useRef<HTMLInputElement>(null);
  const caret = useRef<number | null>(null);
  const text = value ? group(String(Math.round(value))) : "";

  useLayoutEffect(() => {
    const input = ref.current;
    if (!input || caret.current === null) return;
    let seen = 0, position = 0;
    while (position < text.length && seen < caret.current) if (/\d/.test(text[position++])) seen++;
    input.setSelectionRange(position, position);
    caret.current = null;
  });

  return (
    <div className="input amount">
      <input
        ref={ref} id={id} aria-label={label} inputMode="numeric" autoComplete="off" placeholder="0" value={text}
        onChange={(e) => {
          const raw = e.target.value;
          caret.current = raw.slice(0, e.target.selectionStart ?? raw.length).replace(/\D/g, "").length;
          // a pasted "1500.50" must not turn into 150050
          onChange(Number(raw.replace(/[.,]\d{0,2}$/, "").replace(/\D/g, "").slice(0, 15)));
        }}
      />
      <span className="unit">{t("uzs")}</span>
    </div>
  );
}

export function NumberInput({ id, value, onChange, min, max, integer = false }: {
  id?: string; value: number; onChange: (v: number) => void; min: number; max: number; integer?: boolean;
}) {
  const [draft, setDraft] = useState<string | null>(null);
  return (
    <div className="input">
      <input
        id={id} inputMode={integer ? "numeric" : "decimal"} autoComplete="off" value={draft ?? String(value)}
        onFocus={(e) => e.target.select()}
        onBlur={() => setDraft(null)}
        onChange={(e) => {
          const next = e.target.value.replace(",", ".");
          if (!(integer ? /^\d*$/ : /^\d*\.?\d*$/).test(next)) return;
          setDraft(next);
          const number = Number(next);
          if (next !== "" && Number.isFinite(number)) onChange(Math.min(max, Math.max(min, number)));
        }}
      />
    </div>
  );
}

export function Stepper({ id, value, onChange, min, max }: { id?: string; value: number; onChange: (v: number) => void; min: number; max: number }) {
  const { t } = useStore();
  return (
    <div className="stepper">
      <button type="button" aria-label={t("decrease")} disabled={value <= min} onClick={() => onChange(value - 1)}><Minus size={16} /></button>
      <output id={id}>{value}</output>
      <button type="button" aria-label={t("increase")} disabled={value >= max} onClick={() => onChange(value + 1)}><Plus size={16} /></button>
    </div>
  );
}

export function Slider({ label, value, onChange, min, max, step = 1, unit = "" }: {
  label: string; value: number; onChange: (v: number) => void; min: number; max: number; step?: number; unit?: string;
}) {
  const id = useId();
  return (
    <div className="slider">
      <label htmlFor={id}>{label}</label>
      <output htmlFor={id}>{value}{unit}</output>
      <input id={id} type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))}
        style={{ "--fill": `${((value - min) / (max - min)) * 100}%` } as React.CSSProperties} />
    </div>
  );
}

export function Switch({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <label className="switch">
      <input type="checkbox" role="switch" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span aria-hidden="true" className="track" />
      <span>{label}</span>
    </label>
  );
}

export function Segmented<V extends string>({ options, value, onChange, label }: {
  options: { value: V; label: string }[]; value: V; onChange: (v: V) => void; label: string;
}) {
  return (
    <div className="segmented" role="group" aria-label={label}>
      {options.map((o) => (
        <button key={o.value} type="button" aria-pressed={o.value === value} onClick={() => onChange(o.value)}>{o.label}</button>
      ))}
    </div>
  );
}

export function Alert({ kind, children }: { kind: "error" | "warning" | "info" | "ok"; children: ReactNode }) {
  const Icon = { error: CircleAlert, warning: AlertTriangle, info: Info, ok: Check }[kind];
  return (
    <div className={`alert ${kind}`} role={kind === "error" ? "alert" : "status"}>
      <Icon size={18} aria-hidden="true" />
      <div>{children}</div>
    </div>
  );
}

export function Table({ head, rows, scroll }: { head: string[]; rows: (string | number)[][]; scroll?: boolean }) {
  return (
    <div className={`table ${scroll ? "tall" : ""}`} tabIndex={0}>
      <table>
        <thead><tr>{head.map((h, i) => <th key={i} scope="col">{h}</th>)}</tr></thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>{row.map((cell, j) => (j === 0 ? <th key={j} scope="row">{cell}</th> : <td key={j}>{typeof cell === "number" ? money(cell) : cell}</td>))}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** How much of the reserve target the savings cover. */
export function Meter({ label, share, na }: { label: string; share: number | null; na: string }) {
  return (
    <div className="meter">
      <span>{label}</span>
      <strong>{share === null ? na : `${Math.round(share * 100)}%`}</strong>
      <div className="bar" role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(Math.min(1, share ?? 0) * 100)}>
        <i style={{ width: `${Math.min(1, share ?? 0) * 100}%` }} className={share !== null && share >= 1 ? "full" : ""} />
      </div>
    </div>
  );
}
