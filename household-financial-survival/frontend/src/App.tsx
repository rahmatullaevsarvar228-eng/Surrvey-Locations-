import { useEffect, useState } from "react";
import { PAGES, Shell, type PageId } from "./components/Shell";
import { Alert } from "./components/ui";
import { Dashboard } from "./pages/Dashboard";
import { Income, Profile, Savings } from "./pages/Inputs";
import { Loans } from "./pages/Loans";
import { Reports, SettingsPage } from "./pages/Other";
import { Strategy } from "./pages/Strategy";
import { Stress } from "./pages/Stress";
import { useStore } from "./state";

const SCREENS: Record<PageId, () => React.ReactNode> = {
  dashboard: Dashboard, profile: Profile, income: Income, savings: Savings, loans: Loans,
  stress: Stress, strategy: Strategy, reports: Reports, settings: SettingsPage,
};

const fromHash = (): PageId => {
  const id = location.hash.slice(1);
  return id in PAGES ? (id as PageId) : "dashboard";
};

export function App() {
  const [page, setPage] = useState(fromHash);
  const { failed, retry, t, resetCount } = useStore();

  useEffect(() => {
    const onChange = () => setPage(fromHash());
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);

  const Screen = SCREENS[page];
  return (
    <Shell page={page}>
      {failed && (
        <Alert kind="error">
          <p>{t("loading_failed")}</p>
          <button type="button" className="button" onClick={retry}>{t("try_again")}</button>
        </Alert>
      )}
      <Screen key={resetCount} />
    </Shell>
  );
}
