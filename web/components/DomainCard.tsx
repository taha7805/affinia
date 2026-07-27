"use client";

import Link from "next/link";
import { useI18n } from "./I18nProvider";
import type { DomainMeta } from "@/lib/types";

export function DomainCard({ domain, index }: { domain: DomainMeta; index: number }) {
  const { d } = useI18n();
  const local = d.domains[domain.key];
  const name = local?.name ?? domain.name;
  const description = local?.description ?? domain.description;

  return (
    <Link
      href={`/domain/${domain.key}`}
      className="card-hover group glass animate-fade-up relative overflow-hidden rounded-2xl p-6"
      style={{ animationDelay: `${index * 70}ms` }}
    >
      <div
        className="absolute inset-x-0 top-0 h-1 opacity-80"
        style={{ background: domain.accent }}
        aria-hidden
      />
      <div
        className="mb-4 grid h-14 w-14 place-items-center rounded-2xl text-3xl"
        style={{ background: `${domain.accent}22` }}
      >
        {domain.icon}
      </div>
      <h3 className="text-xl font-semibold tracking-tight">{name}</h3>
      <p className="mt-1.5 text-sm leading-relaxed text-white/55">{description}</p>
      <span className="mt-5 inline-flex items-center gap-1 text-sm font-medium text-white/70 transition-colors group-hover:text-white">
        {d.start}
        <span className="transition-transform group-hover:translate-x-1 rtl:rotate-180">→</span>
      </span>
    </Link>
  );
}
