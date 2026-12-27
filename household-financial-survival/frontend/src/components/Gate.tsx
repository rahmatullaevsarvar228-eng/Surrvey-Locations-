import { ArrowRight, Wallet } from "lucide-react";
import type { ReactNode } from "react";
import { useStore } from "../state";
import type { Analysis } from "../types";
import { Alert } from "./ui";

/** Shows results only when they can be calculated, and says why when not. */
export function Gate({ children }: { children: (a: Analysis, results: NonNullable<Analysis["results"]>) => ReactNode }) {
  const { analysis, t } = useStore();
  if (!analysis) return <Skeleton />;
  if (analysis.blocked.length)
    return (
      <Alert kind="error">
        <p>{t("loans_blocked", { value: analysis.blocked.join(", ") })}</p>
        <a className="button" href="#loans">{t("go_loans")}</a>
      </Alert>
    );
  if (!analysis.results)
    return (
      <div className="empty">
        <Wallet size={32} strokeWidth={1.5} aria-hidden="true" />
        <p>{t("need_data")}</p>
        <a className="button primary" href="#income">{t("enter_data")}<ArrowRight size={16} /></a>
      </div>
    );
  return <>{children(analysis, analysis.results)}</>;
}

export function Skeleton() {
  return (
    <div className="skeleton" aria-busy="true">
      <div /><div /><div /><div className="wide" />
    </div>
  );
}
