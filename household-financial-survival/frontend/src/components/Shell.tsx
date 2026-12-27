import { ArrowLeftRight, Banknote, Download, LayoutDashboard, Landmark, Menu, PiggyBank, RotateCcw, Settings, TrendingDown, Users, X } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useStore } from "../state";
import { Segmented } from "./ui";

export const PAGES = {
  dashboard: { key: "nav_dashboard", Icon: LayoutDashboard },
  profile: { key: "nav_profile", Icon: Users },
  income: { key: "nav_income", Icon: Banknote },
  savings: { key: "nav_savings", Icon: PiggyBank },
  loans: { key: "nav_loans", Icon: Landmark },
  stress: { key: "nav_stress", Icon: TrendingDown },
  strategy: { key: "nav_strategy", Icon: ArrowLeftRight },
  reports: { key: "nav_reports", Icon: Download },
  settings: { key: "nav_settings", Icon: Settings },
} as const;

export type PageId = keyof typeof PAGES;

const GROUPS: [string | null, PageId[]][] = [
  [null, ["dashboard"]],
  ["nav_group_data", ["profile", "income", "savings", "loans"]],
  ["nav_group_results", ["stress", "strategy", "reports"]],
  [null, ["settings"]],
];

export function ResetButton({ className = "" }: { className?: string }) {
  const { t, reset } = useStore();
  const dialog = useRef<HTMLDialogElement>(null);
  return (
    <>
      <button type="button" className={`button ${className}`} onClick={() => dialog.current?.showModal()}>
        <RotateCcw size={16} />{t("reset_all")}
      </button>
      <dialog ref={dialog} aria-label={t("reset_all")}>
        <p>{t("reset_question")}</p>
        <div className="dialog-actions">
          <button type="button" className="button" onClick={() => dialog.current?.close()}>{t("cancel")}</button>
          <button type="button" className="button danger" onClick={() => { reset(); dialog.current?.close(); }}>{t("reset_confirm")}</button>
        </div>
      </dialog>
    </>
  );
}

export function Shell({ page, children }: { page: PageId; children: ReactNode }) {
  const { t, lang, setLang } = useStore();
  const [open, setOpen] = useState(false);

  useEffect(() => { setOpen(false); window.scrollTo(0, 0); }, [page]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <div className="shell">
      <header className="topbar">
        <button type="button" aria-label={t("menu")} aria-expanded={open} onClick={() => setOpen(true)}><Menu size={22} /></button>
        <span>{t("app_title")}</span>
      </header>
      {open && <div className="scrim" onClick={() => setOpen(false)} />}
      <aside className={open ? "sidebar open" : "sidebar"}>
        <div className="brand">
          <img src="/favicon.svg" alt="" width="32" height="32" />
          <span>{t("app_title")}</span>
          <button type="button" className="close" aria-label={t("close")} onClick={() => setOpen(false)}><X size={20} /></button>
        </div>
        <nav>
          {GROUPS.map(([title, ids], i) => (
            <div key={i} className="nav-group">
              {title && <span className="nav-title">{t(title)}</span>}
              {ids.map((id) => {
                const { key, Icon } = PAGES[id];
                return (
                  <a key={id} href={`#${id}`} aria-current={id === page ? "page" : undefined} onClick={() => setOpen(false)}>
                    <Icon size={18} strokeWidth={1.75} aria-hidden="true" />{t(key)}
                  </a>
                );
              })}
            </div>
          ))}
        </nav>
        <div className="sidebar-foot">
          <Segmented label={t("language")} value={lang} onChange={setLang} options={[{ value: "en", label: "English" }, { value: "ru", label: "Русский" }, { value: "uz", label: "O‘zbek" }]} />
          <ResetButton className="ghost" />
          <p>{t("privacy_notice")}</p>
        </div>
      </aside>
      <main>
        <div className="content">
          <h1>{t(PAGES[page].key)}</h1>
          {children}
          <footer>{t("disclaimer")}</footer>
        </div>
      </main>
    </div>
  );
}
