import type { Lang } from "./types";

export const money = (v: number) => {
  const text = Math.round(v).toLocaleString("en-US").replace(/,/g, "\u00a0");
  return text === "-0" ? "0" : text;
};

export const compact = (v: number, lang: Lang) =>
  new Intl.NumberFormat(lang === "ru" ? "ru-RU" : "en-US", { notation: "compact", maximumFractionDigits: 1 }).format(v);
