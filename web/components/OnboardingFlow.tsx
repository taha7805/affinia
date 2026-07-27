"use client";

import { useState } from "react";
import { QuestionStep } from "./QuestionStep";
import { RecommendationCard } from "./RecommendationCard";
import { useI18n } from "./I18nProvider";
import { getRecommendations } from "@/lib/api";
import { interpolate } from "@/lib/i18n";
import type {
  Answers,
  DomainMeta,
  Question,
  Recommendation,
} from "@/lib/types";

type Phase = "onboarding" | "loading" | "results" | "error";

export function OnboardingFlow({
  domain,
  questions,
}: {
  domain: DomainMeta;
  questions: Question[];
}) {
  const { d } = useI18n();
  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState<Answers>({});
  const [phase, setPhase] = useState<Phase>("onboarding");
  const [results, setResults] = useState<Recommendation[]>([]);

  const domainName = d.domains[domain.key]?.name ?? domain.name;
  const total = questions.length;
  const current = questions[step];
  const isLast = step === total - 1;

  function setAnswer(v: string | string[]) {
    setAnswers((a) => ({ ...a, [current.id]: v }));
  }

  async function submit() {
    setPhase("loading");
    try {
      const res = await getRecommendations(domain.key, answers, 12);
      setResults(res.recommendations);
      setPhase("results");
    } catch {
      setPhase("error");
    }
  }

  function restart() {
    setStep(0);
    setAnswers({});
    setResults([]);
    setPhase("onboarding");
  }

  if (phase === "results") {
    return (
      <div>
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">
              {domain.icon} {interpolate(d.resultsTitle, { domain: domainName })}
            </h1>
            <p className="mt-1 text-sm text-white/50">
              {interpolate(d.resultsSubtitle, { n: results.length })}
            </p>
          </div>
          <button
            onClick={restart}
            className="glass rounded-full px-4 py-2 text-sm font-medium transition-colors hover:bg-white/10"
          >
            ↺ {d.startOver}
          </button>
        </div>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {results.map((rec, i) => (
            <RecommendationCard key={rec.item_id} rec={rec} accent={domain.accent} index={i} />
          ))}
        </div>
      </div>
    );
  }

  if (phase === "loading") {
    return (
      <div className="grid min-h-[50vh] place-items-center">
        <div className="text-center">
          <div
            className="mx-auto h-12 w-12 animate-spin rounded-full border-2 border-white/15"
            style={{ borderTopColor: domain.accent }}
          />
          <p className="mt-5 text-white/60">{d.loading}</p>
        </div>
      </div>
    );
  }

  if (phase === "error") {
    return (
      <div className="glass mx-auto max-w-md rounded-2xl p-8 text-center">
        <p className="text-white/70">{d.error}</p>
        <button
          onClick={() => setPhase("onboarding")}
          className="mt-4 rounded-full bg-white/10 px-4 py-2 text-sm hover:bg-white/15"
        >
          {d.tryAgain}
        </button>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl">
      <div className="mb-8">
        <div className="mb-2 flex items-center justify-between text-xs text-white/45">
          <span>
            {domain.icon} {domainName}
          </span>
          <span>{interpolate(d.step, { n: step + 1, total })}</span>
        </div>
        <div className="h-1.5 overflow-hidden rounded-full bg-white/5">
          <div
            className="h-full rounded-full transition-all duration-500"
            style={{ width: `${((step + 1) / total) * 100}%`, background: domain.accent }}
          />
        </div>
      </div>

      <div className="glass rounded-2xl p-6 sm:p-8">
        <QuestionStep
          key={current.id}
          question={current}
          value={answers[current.id]}
          onChange={setAnswer}
          accent={domain.accent}
        />
      </div>

      <div className="mt-6 flex items-center justify-between">
        <button
          onClick={() => setStep((s) => Math.max(0, s - 1))}
          disabled={step === 0}
          className="rounded-full px-4 py-2 text-sm text-white/60 transition-colors hover:text-white disabled:opacity-30"
        >
          <span className="inline-block rtl:rotate-180">←</span> {d.back}
        </button>
        {isLast ? (
          <button
            onClick={submit}
            className="rounded-full px-6 py-2.5 text-sm font-semibold text-[#0a0a0f] shadow-lg transition-transform hover:scale-[1.03]"
            style={{ background: domain.accent }}
          >
            {d.getRecs} <span className="inline-block rtl:rotate-180">→</span>
          </button>
        ) : (
          <button
            onClick={() => setStep((s) => Math.min(total - 1, s + 1))}
            className="rounded-full px-6 py-2.5 text-sm font-semibold text-[#0a0a0f] transition-transform hover:scale-[1.03]"
            style={{ background: domain.accent }}
          >
            {d.next} <span className="inline-block rtl:rotate-180">→</span>
          </button>
        )}
      </div>
    </div>
  );
}
