"use client";

import type { Question } from "@/lib/types";

function Chip({
  label,
  active,
  onClick,
  accent,
}: {
  label: string;
  active: boolean;
  onClick: () => void;
  accent: string;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className="rounded-full border px-3.5 py-1.5 text-sm transition-all"
      style={
        active
          ? { background: accent, borderColor: accent, color: "#0a0a0f" }
          : { borderColor: "rgba(255,255,255,0.12)", color: "rgba(255,255,255,0.7)" }
      }
    >
      {label}
    </button>
  );
}

export function QuestionStep({
  question,
  value,
  onChange,
  accent,
}: {
  question: Question;
  value: string | string[] | undefined;
  onChange: (v: string | string[]) => void;
  accent: string;
}) {
  const isMulti = question.kind === "multi";
  const isSingle = question.kind === "single" || question.kind === "era";

  const selected: string[] = Array.isArray(value) ? value : value ? [value] : [];

  const toggle = (opt: string) => {
    if (isMulti) {
      onChange(
        selected.includes(opt)
          ? selected.filter((s) => s !== opt)
          : [...selected, opt],
      );
    } else {
      onChange(opt);
    }
  };

  return (
    <div className="animate-fade-up">
      <h2 className="text-2xl font-semibold tracking-tight">{question.prompt}</h2>
      {question.help && (
        <p className="mt-1.5 text-sm text-white/50">{question.help}</p>
      )}

      <div className="mt-6">
        {(isMulti || isSingle) && (
          <div className="flex flex-wrap gap-2.5">
            {question.options.map((opt) => (
              <Chip
                key={opt}
                label={opt}
                active={selected.includes(opt)}
                onClick={() => toggle(opt)}
                accent={accent}
              />
            ))}
          </div>
        )}

        {question.kind === "text" && (
          <textarea
            value={typeof value === "string" ? value : ""}
            onChange={(e) => onChange(e.target.value)}
            rows={3}
            placeholder="Type freely…"
            className="w-full resize-none rounded-xl border border-white/10 bg-white/5 p-4 text-sm outline-none transition-colors placeholder:text-white/30 focus:border-white/25"
          />
        )}
      </div>
    </div>
  );
}
