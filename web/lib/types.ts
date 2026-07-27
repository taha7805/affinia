export interface DomainMeta {
  key: string;
  name: string;
  icon: string;
  description: string;
  accent: string;
}

export type QuestionKind = "multi" | "single" | "text" | "era";

export interface Question {
  id: string;
  prompt: string;
  kind: QuestionKind;
  options: string[];
  help: string;
}

export interface QuestionsResponse {
  domain: DomainMeta;
  questions: Question[];
}

import type { Reason } from "./i18n";

export interface Recommendation {
  item_id: string | number;
  title: string;
  subtitle: string;
  categories: string[];
  year: number | null;
  image_url: string;
  score: number;
  contributions: Record<string, number>;
  reasons: Reason[];
}

export interface RecommendResponse {
  domain: DomainMeta;
  profile: {
    categories: string[];
    text: string;
    era: [number, number] | null;
    popularity_pref: string;
  };
  recommendations: Recommendation[];
}

export type Answers = Record<string, string | string[]>;
