import { DomainCard } from "@/components/DomainCard";
import { getDomains } from "@/lib/api";
import type { DomainMeta } from "@/lib/types";

export default async function Home() {
  let domains: DomainMeta[] = [];
  let error = false;
  try {
    domains = await getDomains();
  } catch {
    error = true;
  }

  return (
    <div>
      <section className="animate-fade-up py-10 text-center sm:py-16">
        <span className="glass inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-xs font-medium text-white/70">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
          Explainable · Multi-domain · Cold-start ready
        </span>
        <h1 className="mx-auto mt-6 max-w-3xl text-4xl font-bold leading-tight tracking-tight sm:text-6xl">
          Recommendations that{" "}
          <span className="bg-gradient-to-r from-indigo-400 via-fuchsia-400 to-rose-400 bg-clip-text text-transparent">
            understand you
          </span>
        </h1>
        <p className="mx-auto mt-5 max-w-xl text-base leading-relaxed text-white/55 sm:text-lg">
          Pick a domain, answer a few quick questions, and get a curated shortlist —
          each pick explained with the exact signals behind it.
        </p>
      </section>

      <section>
        <h2 className="mb-5 text-sm font-medium uppercase tracking-widest text-white/40">
          Choose a domain
        </h2>
        {error ? (
          <div className="glass rounded-2xl p-8 text-center text-white/60">
            Could not reach the recommendation API. Make sure the backend is running
            (<code className="text-white/80">uvicorn api.app:app</code>).
          </div>
        ) : (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {domains.map((d, i) => (
              <DomainCard key={d.key} domain={d} index={i} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
