"use client";

import { useEffect, useState } from "react";

interface Stats {
  uptime_seconds: number;
  total_requests: number;
  requests_per_minute: number;
  avg_latency_ms: number;
  p95_latency_ms: number;
  most_requested_domains: [string, number][];
  by_endpoint: Record<string, number>;
  cache: { backend: string; hits: number; misses: number; hit_ratio: number };
}

function Tile({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="glass rounded-2xl p-5">
      <div className="text-xs uppercase tracking-widest text-white/40">{label}</div>
      <div className="mt-2 text-3xl font-bold tracking-tight">{value}</div>
      {hint && <div className="mt-1 text-xs text-white/40">{hint}</div>}
    </div>
  );
}

export default function StatsPage() {
  const [s, setS] = useState<Stats | null>(null);
  const [err, setErr] = useState(false);

  useEffect(() => {
    const load = () =>
      fetch("/api/stats", { cache: "no-store" })
        .then((r) => r.json())
        .then(setS)
        .catch(() => setErr(true));
    load();
    const id = setInterval(load, 3000);
    return () => clearInterval(id);
  }, []);

  if (err) return <p className="text-white/60">Could not reach the API.</p>;
  if (!s) return <p className="text-white/50">Loading metrics…</p>;

  const maxDomain = Math.max(1, ...s.most_requested_domains.map(([, n]) => n));

  return (
    <div className="animate-fade-up">
      <div className="mb-6 flex items-center gap-2">
        <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-400" />
        <h1 className="text-2xl font-bold tracking-tight">Live monitoring</h1>
        <span className="text-sm text-white/40">· auto-refreshing every 3s</span>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Tile label="Total requests" value={s.total_requests.toLocaleString()} />
        <Tile label="Requests / min" value={s.requests_per_minute.toFixed(1)} />
        <Tile label="Cache hit ratio" value={`${(s.cache.hit_ratio * 100).toFixed(0)}%`}
          hint={`${s.cache.backend} · ${s.cache.hits} hits / ${s.cache.misses} misses`} />
        <Tile label="Avg latency" value={`${s.avg_latency_ms.toFixed(0)} ms`} />
        <Tile label="p95 latency" value={`${s.p95_latency_ms.toFixed(0)} ms`} />
        <Tile label="Uptime" value={`${Math.floor(s.uptime_seconds / 60)}m ${s.uptime_seconds % 60}s`} />
      </div>

      <h2 className="mb-3 mt-10 text-sm font-medium uppercase tracking-widest text-white/40">
        Most requested domains
      </h2>
      <div className="glass space-y-3 rounded-2xl p-5">
        {s.most_requested_domains.length === 0 && (
          <p className="text-sm text-white/40">No recommendations yet.</p>
        )}
        {s.most_requested_domains.map(([name, n]) => (
          <div key={name} className="flex items-center gap-3">
            <span className="w-24 text-sm capitalize text-white/70">{name}</span>
            <div className="h-2 flex-1 overflow-hidden rounded-full bg-white/5">
              <div
                className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-rose-500"
                style={{ width: `${(n / maxDomain) * 100}%` }}
              />
            </div>
            <span className="w-10 text-right text-sm text-white/50">{n}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
