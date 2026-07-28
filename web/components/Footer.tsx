"use client";

import { useI18n } from "./I18nProvider";

export function Footer() {
  const { d } = useI18n();
  return (
    <footer className="mt-16 border-t border-white/5 pt-6 text-center text-xs text-white/40">
      <div>{d.tagline}</div>
      <a href="/stats" className="mt-2 inline-block text-white/30 transition-colors hover:text-white/60">
        Live monitoring →
      </a>
    </footer>
  );
}
