import { Download, FileSpreadsheet, FileText } from "lucide-react";
import { useState } from "react";
import { Gate } from "../components/Gate";
import { ResetButton } from "../components/Shell";
import { Alert, Panel, Segmented } from "../components/ui";
import { payload, useStore } from "../state";

function Export({ kind, label, about, Icon }: { kind: "xlsx" | "pdf"; label: string; about: string; Icon: typeof FileText }) {
  const { t, data, lang } = useStore();
  const [state, setState] = useState<"idle" | "busy" | "failed">("idle");

  async function download() {
    setState("busy");
    try {
      const response = await fetch(`/api/export/${kind}`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload(data, lang, t)),
      });
      if (!response.ok) throw new Error(String(response.status));
      const url = URL.createObjectURL(await response.blob());
      const link = Object.assign(document.createElement("a"), { href: url, download: `household_financial_survival.${kind}` });
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setState("idle");
    } catch {
      setState("failed");
    }
  }

  return (
    <Panel className="export">
      <Icon size={32} strokeWidth={1.5} aria-hidden="true" />
      <p>{about}</p>
      <button type="button" className="button primary" onClick={download} disabled={state === "busy"}>
        <Download size={16} />{state === "busy" ? t("preparing") : label}
      </button>
      {state === "failed" && <Alert kind="error">{t("export_failed")}</Alert>}
    </Panel>
  );
}

export function Reports() {
  const { t } = useStore();
  return (
    <Gate>
      {() => (
        <div className="columns">
          <Export kind="xlsx" label={t("download_excel")} about={t("excel_about")} Icon={FileSpreadsheet} />
          <Export kind="pdf" label={t("download_pdf")} about={t("pdf_about")} Icon={FileText} />
        </div>
      )}
    </Gate>
  );
}

export function SettingsPage() {
  const { t, lang, setLang } = useStore();
  return (
    <>
      <Panel title={t("language")} className="narrow">
        <Segmented label={t("language")} value={lang} onChange={setLang} options={[{ value: "en", label: "English" }, { value: "ru", label: "Русский" }, { value: "uz", label: "O‘zbek" }]} />
      </Panel>
      <Panel title={t("privacy")}>
        <ul className="insights">
          {["privacy_cloud", "privacy_storage", "privacy_limits", "privacy_reset"].map((k) => <li key={k}>{t(k)}</li>)}
        </ul>
        <ResetButton className="start" />
      </Panel>
    </>
  );
}
