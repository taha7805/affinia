"use client";

import { ContributionBar } from "./ContributionBar";
import { useI18n } from "./I18nProvider";
import { renderReason } from "@/lib/i18n";
import type { Recommendation } from "@/lib/types";

function initials(title: string): string {
  return title.slice(0, 2).toUpperCase();
}

export function RecommendationCard({
  rec,
  accent,
  index,
}: {
  rec: Recommendation;
  accent: string;
  index: number;
}) {
  const { d } = useI18n();
  return (
    <article
      className="card-hover glass animate-fade-up flex flex-col overflow-hidden rounded-2xl"
      style={{ animationDelay: `${index * 55}ms` }}
    >
      <div className="relative aspect-[3/2] overflow-hidden">
        {rec.image_url ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={rec.image_url}
            alt={rec.title}
            loading="lazy"
            className="h-full w-full object-cover"
          />
        ) : (
          <div
            className="grid h-full w-full place-items-center text-3xl font-bold text-white/80"
            style={{
              background: `linear-gradient(135deg, ${accent}55, ${accent}12)`,
            }}
          >
            {initials(rec.title)}
          </div>
        )}
        {rec.year && (
          <span className="absolute right-2 top-2 rounded-md bg-black/50 px-2 py-0.5 text-[11px] font-medium text-white/80 backdrop-blur">
            {rec.year}
          </span>
        )}
      </div>

      <div className="flex flex-1 flex-col p-4">
        <h3 className="line-clamp-2 font-semibold leading-snug">{rec.title}</h3>
        {rec.subtitle && (
          <p className="mt-0.5 text-xs text-white/45">{rec.subtitle}</p>
        )}

        <div className="mt-2 flex flex-wrap gap-1.5">
          {rec.categories.slice(0, 3).map((c) => (
            <span
              key={c}
              className="rounded-md bg-white/5 px-1.5 py-0.5 text-[10px] text-white/60"
            >
              {c}
            </span>
          ))}
        </div>

        <div className="mt-3">
          <ContributionBar contributions={rec.contributions} />
        </div>

        <ul className="mt-3 space-y-1 border-t border-white/5 pt-3">
          {rec.reasons.slice(0, 3).map((r, i) => (
            <li key={i} className="text-[11px] leading-snug text-white/60">
              ✔ {renderReason(r, d)}
            </li>
          ))}
        </ul>
      </div>
    </article>
  );
}
