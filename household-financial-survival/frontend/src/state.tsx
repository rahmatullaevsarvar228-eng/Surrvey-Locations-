import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { Analysis, Inputs, Lang, Loan, Shock } from "./types";

// Everything the user types lives in React state only: nothing is written to
// localStorage, cookies or the URL, so reloading the page starts empty.

const CATEGORIES: [string, boolean][] = [
  ["cat_housing", true], ["cat_utilities", true], ["cat_food", true], ["cat_transport", true],
  ["cat_health", true], ["cat_education", true], ["cat_other_essential", true],
  ["cat_entertainment", false], ["cat_restaurants", false], ["cat_shopping", false],
  ["cat_travel", false], ["cat_other_discretionary", false],
];

export const DEFAULT_SHOCK: Shock = {
  income_drop_pct: 20, income_drop_months: 2, expense_increase_pct: 10,
  expense_start_month: 1, expense_duration_months: 12,
};

let lastId = 100;
export const newId = () => ++lastId;

export const freshInputs = (): Inputs => ({
  members: 1, main_income: 0, additional_income: 0, other_income: 0, irregular_income: 0,
  include_irregular: false,
  expenses: CATEGORIES.map(([key, essential]) => ({ id: newId(), key, name: null, amount: 0, essential })),
  available_savings: 0, protected_savings: 0, reserve_months: 3, loans: [],
  shock: { ...DEFAULT_SHOCK }, buffer_auto: true, cash_buffer: 0,
});

export const newLoan = (): Loan => ({
  id: newId(), name: "", balance: 0, annual_rate: 0, monthly_payment: 0, remaining_months: 12,
  original_amount: 0, next_payment_date: "", prepayment_fee_pct: 0, prepayment_fee_fixed: 0, confirmed: null,
});

export const signature = (l: Loan) => [l.balance, l.annual_rate, l.monthly_payment, l.remaining_months].join("|");

type Vars = Record<string, string | number>;
export type T = (key: string, vars?: Vars) => string;

export function payload(data: Inputs, lang: Lang, t: T) {
  const { loans, shock, buffer_auto, cash_buffer, expenses, ...rest } = data;
  return {
    lang, shock,
    cash_buffer: buffer_auto ? null : cash_buffer,
    household: {
      ...rest,
      expenses: expenses.map((e) => ({ name: e.name ?? t(e.key), amount: e.amount, essential: e.essential })),
      loans: loans.map(({ id: _, confirmed, ...l }) => ({
        ...l,
        original_amount: l.original_amount || null,
        next_payment_date: l.next_payment_date || null,
        confirmed: confirmed === signature({ ...l, id: 0, confirmed }),
      })),
    },
  };
}

interface Store {
  lang: Lang; setLang: (l: Lang) => void; t: T;
  data: Inputs; patch: (p: Partial<Inputs>) => void; update: (fn: (d: Inputs) => Inputs) => void;
  reset: () => void; resetCount: number;
  analysis: Analysis | null; failed: boolean; retry: () => void;
}

const Context = createContext<Store | null>(null);
export const useStore = () => useContext(Context)!;

export function StoreProvider({ texts, children }: { texts: Record<Lang, Record<string, string>>; children: ReactNode }) {
  const [lang, setLang] = useState<Lang>("en");
  const [data, setData] = useState<Inputs>(freshInputs);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [resetCount, setResetCount] = useState(0);
  const first = useRef(true);

  const t = useCallback<T>(
    (key, vars) => (texts[lang][key] ?? key).replace(/\{(\w+)\}/g, (_, v) => String(vars?.[v] ?? "")),
    [texts, lang],
  );

  useEffect(() => {
    document.documentElement.lang = lang;
    document.title = t("app_title");
  }, [lang, t]);

  useEffect(() => {
    const abort = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const response = await fetch("/api/analyze", {
          method: "POST", signal: abort.signal,
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload(data, lang, t)),
        });
        if (!response.ok) throw new Error(String(response.status));
        setAnalysis({ ...(await response.json()), loanIds: data.loans.map((l) => l.id) });
        setFailed(false);
      } catch {
        if (!abort.signal.aborted) setFailed(true);
      }
    }, first.current ? 0 : 250);
    first.current = false;
    return () => { clearTimeout(timer); abort.abort(); };
  }, [data, lang, t, attempt]);

  const value = useMemo<Store>(() => ({
    lang, setLang, t, data, analysis, failed, resetCount,
    patch: (p) => setData((d) => ({ ...d, ...p })),
    update: setData,
    reset: () => { setData(freshInputs()); setAnalysis(null); setResetCount((n) => n + 1); },
    retry: () => setAttempt((n) => n + 1),
  }), [lang, t, data, analysis, failed, resetCount]);

  return <Context.Provider value={value}>{children}</Context.Provider>;
}
