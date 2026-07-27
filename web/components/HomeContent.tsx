"use client";

import { DomainCard } from "./DomainCard";
import { useI18n } from "./I18nProvider";
import type { DomainMeta } from "@/lib/types";

export function HomeContent({
  domains,
  error,
}: {
  domains: DomainMeta[];
  error: boolean;
}) {
  const { d } = useI18n();

  return (
    <div>
      <section className="animate-fade-up py-10 text-center sm:py-16">
        <span className="glass inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-xs font-medium text-white/70">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
          {d.badge}
        </span>
        <h1 className="mx-auto mt-6 max-w-3xl text-4xl font-bold leading-tight tracking-tight sm:text-6xl">
          {d.title1}{" "}
          <span className="bg-gradient-to-r from-indigo-400 via-fuchsia-400 to-rose-400 bg-clip-text text-transparent">
            {d.titleAccent}
          </span>
        </h1>
        <p className="mx-auto mt-5 max-w-xl text-base leading-relaxed text-white/55 sm:text-lg">
          {d.subtitle}
        </p>
      </section>

      <section>
        <h2 className="mb-5 text-sm font-medium uppercase tracking-widest text-white/40">
          {d.chooseDomain}
        </h2>
        {error ? (
          <div className="glass rounded-2xl p-8 text-center text-white/60">{d.apiError}</div>
        ) : (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {domains.map((dm, i) => (
              <DomainCard key={dm.key} domain={dm} index={i} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
