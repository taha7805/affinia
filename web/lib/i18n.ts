export type Locale = "en" | "es" | "fa" | "ar";

export const LOCALES: { code: Locale; label: string; dir: "ltr" | "rtl" }[] = [
  { code: "en", label: "English", dir: "ltr" },
  { code: "es", label: "Español", dir: "ltr" },
  { code: "fa", label: "فارسی", dir: "rtl" },
  { code: "ar", label: "العربية", dir: "rtl" },
];

export function dirOf(locale: Locale): "ltr" | "rtl" {
  return locale === "fa" || locale === "ar" ? "rtl" : "ltr";
}

type Dict = {
  tagline: string;
  badge: string;
  title1: string;
  titleAccent: string;
  subtitle: string;
  chooseDomain: string;
  apiError: string;
  start: string;
  step: string; // "Step {n} / {total}"
  back: string;
  next: string;
  getRecs: string;
  loading: string;
  error: string;
  tryAgain: string;
  resultsTitle: string; // "Your {domain} shortlist"
  resultsSubtitle: string; // "{n} picks · each explained by its signals"
  startOver: string;
  typeFreely: string;
  prompts: Record<string, string>;
  help: Record<string, string>;
  options: { era: Record<string, string>; popularity: Record<string, string> };
  reasons: { match: string; inPicks: string; rating: string; overall: string };
  domains: Record<string, { name: string; description: string }>;
};

const domainNames = (
  en: Record<string, [string, string]>,
): Record<string, { name: string; description: string }> =>
  Object.fromEntries(
    Object.entries(en).map(([k, [name, description]]) => [k, { name, description }]),
  );

export const dict: Record<Locale, Dict> = {
  en: {
    tagline:
      "Two-stage recommender · Sentence-Transformers + FAISS · Learning-to-Rank · Explainable by design",
    badge: "Explainable · Multi-domain · Cold-start ready",
    title1: "Recommendations that",
    titleAccent: "understand you",
    subtitle:
      "Pick a domain, answer a few quick questions, and get a curated shortlist — each pick explained with the exact signals behind it.",
    chooseDomain: "Choose a domain",
    apiError: "Could not reach the recommendation API. Make sure the backend is running.",
    start: "Start onboarding",
    step: "Step {n} / {total}",
    back: "Back",
    next: "Next",
    getRecs: "Get recommendations",
    loading: "Ranking the catalogue for you…",
    error: "Something went wrong reaching the API.",
    tryAgain: "Try again",
    resultsTitle: "Your {domain} shortlist",
    resultsSubtitle: "{n} picks · each explained by its signals",
    startOver: "Start over",
    typeFreely: "Type freely…",
    prompts: {
      categories: "Which categories do you like?",
      mood: "Describe what you're in the mood for",
      era: "Any era preference?",
      popularity: "Popular hits or hidden gems?",
    },
    help: {
      categories: "Pick a few — we'll blend them.",
      mood: "The more specific, the better the match.",
    },
    options: {
      era: {
        Any: "Any",
        "Classic (pre-1980)": "Classic (pre-1980)",
        "80s & 90s": "80s & 90s",
        "2000s": "2000s",
        "2010s": "2010s",
        "Newest (2020+)": "Newest (2020+)",
      },
      popularity: { any: "Any", popular: "Popular", niche: "Niche" },
    },
    reasons: {
      match: "{v}% match to what you described",
      inPicks: "In your picks: {v}",
      rating: "Highly rated ({v}/{scale})",
      overall: "A strong overall match",
    },
    domains: {},
  },

  es: {
    tagline:
      "Recomendador de dos etapas · Sentence-Transformers + FAISS · Learning-to-Rank · Explicable",
    badge: "Explicable · Multidominio · Sin historial",
    title1: "Recomendaciones que",
    titleAccent: "te entienden",
    subtitle:
      "Elige un dominio, responde unas preguntas y obtén una lista curada — cada elección explicada con las señales exactas detrás de ella.",
    chooseDomain: "Elige un dominio",
    apiError: "No se pudo conectar con la API. Asegúrate de que el backend esté en marcha.",
    start: "Empezar",
    step: "Paso {n} / {total}",
    back: "Atrás",
    next: "Siguiente",
    getRecs: "Ver recomendaciones",
    loading: "Ordenando el catálogo para ti…",
    error: "Algo salió mal al conectar con la API.",
    tryAgain: "Reintentar",
    resultsTitle: "Tu selección de {domain}",
    resultsSubtitle: "{n} elecciones · cada una explicada por sus señales",
    startOver: "Empezar de nuevo",
    typeFreely: "Escribe libremente…",
    prompts: {
      categories: "¿Qué categorías te gustan?",
      mood: "Describe qué te apetece",
      era: "¿Alguna preferencia de época?",
      popularity: "¿Éxitos populares o joyas ocultas?",
    },
    help: {
      categories: "Elige varias — las combinaremos.",
      mood: "Cuanto más específico, mejor la coincidencia.",
    },
    options: {
      era: {
        Any: "Cualquiera",
        "Classic (pre-1980)": "Clásico (antes de 1980)",
        "80s & 90s": "80s y 90s",
        "2000s": "Años 2000",
        "2010s": "Años 2010",
        "Newest (2020+)": "Más reciente (2020+)",
      },
      popularity: { any: "Cualquiera", popular: "Popular", niche: "De nicho" },
    },
    reasons: {
      match: "{v}% de coincidencia con lo que describiste",
      inPicks: "En tus elecciones: {v}",
      rating: "Muy valorado ({v}/{scale})",
      overall: "Una gran coincidencia general",
    },
    domains: {},
  },

  fa: {
    tagline:
      "توصیه‌گر دومرحله‌ای · Sentence-Transformers + FAISS · یادگیری رتبه‌بندی · قابل توضیح",
    badge: "قابل توضیح · چند حوزه‌ای · بدون نیاز به تاریخچه",
    title1: "پیشنهادهایی که",
    titleAccent: "تو را می‌فهمند",
    subtitle:
      "یک حوزه را انتخاب کن، به چند سؤال کوتاه پاسخ بده و یک فهرست منتخب بگیر — هر پیشنهاد با همان سیگنال‌های پشتش توضیح داده می‌شود.",
    chooseDomain: "یک حوزه انتخاب کن",
    apiError: "دسترسی به API ممکن نشد. مطمئن شو که backend در حال اجراست.",
    start: "شروع",
    step: "مرحله‌ی {n} از {total}",
    back: "قبلی",
    next: "بعدی",
    getRecs: "دریافت پیشنهادها",
    loading: "در حال رتبه‌بندی کاتالوگ برای تو…",
    error: "در ارتباط با API مشکلی پیش آمد.",
    tryAgain: "دوباره امتحان کن",
    resultsTitle: "فهرست منتخب {domain} تو",
    resultsSubtitle: "{n} پیشنهاد · هرکدام با سیگنال‌هایش توضیح داده شده",
    startOver: "شروع دوباره",
    typeFreely: "آزادانه بنویس…",
    prompts: {
      categories: "چه دسته‌هایی را دوست داری؟",
      mood: "توصیف کن دنبال چه حال‌وهوایی هستی",
      era: "دوره‌ی خاصی مدنظرت هست؟",
      popularity: "پرطرفدارها یا گوهرهای پنهان؟",
    },
    help: {
      categories: "چندتا انتخاب کن — ترکیبشان می‌کنیم.",
      mood: "هرچه دقیق‌تر، تطبیق بهتر.",
    },
    options: {
      era: {
        Any: "فرقی ندارد",
        "Classic (pre-1980)": "کلاسیک (پیش از ۱۹۸۰)",
        "80s & 90s": "دهه‌ی ۸۰ و ۹۰",
        "2000s": "دهه‌ی ۲۰۰۰",
        "2010s": "دهه‌ی ۲۰۱۰",
        "Newest (2020+)": "جدیدترین (۲۰۲۰ به بعد)",
      },
      popularity: { any: "فرقی ندارد", popular: "پرطرفدار", niche: "خاص‌پسند" },
    },
    reasons: {
      match: "{v}٪ تطبیق با چیزی که توصیف کردی",
      inPicks: "در انتخاب‌های تو: {v}",
      rating: "بسیار محبوب ({v}/{scale})",
      overall: "یک تطبیق کلی قوی",
    },
    domains: {},
  },

  ar: {
    tagline:
      "موصٍّ ثنائي المرحلة · Sentence-Transformers + FAISS · تعلّم الترتيب · قابل للتفسير",
    badge: "قابل للتفسير · متعدد المجالات · بلا سجلّ سابق",
    title1: "توصيات",
    titleAccent: "تفهمك",
    subtitle:
      "اختر مجالاً، أجب عن بضعة أسئلة سريعة، واحصل على قائمة مختارة — كل اختيار مُفسَّر بالإشارات الدقيقة وراءه.",
    chooseDomain: "اختر مجالاً",
    apiError: "تعذّر الوصول إلى واجهة البرمجة. تأكد من تشغيل الخادم.",
    start: "ابدأ",
    step: "الخطوة {n} من {total}",
    back: "رجوع",
    next: "التالي",
    getRecs: "احصل على التوصيات",
    loading: "نُرتّب الكتالوج من أجلك…",
    error: "حدث خطأ أثناء الوصول إلى الـ API.",
    tryAgain: "أعد المحاولة",
    resultsTitle: "قائمتك المختارة من {domain}",
    resultsSubtitle: "{n} اختيارات · كل منها مُفسَّر بإشاراته",
    startOver: "ابدأ من جديد",
    typeFreely: "اكتب بحرية…",
    prompts: {
      categories: "ما الفئات التي تحبها؟",
      mood: "صِف ما ترغب فيه",
      era: "هل لديك تفضيل لحقبة معينة؟",
      popularity: "أعمال رائجة أم جواهر خفية؟",
    },
    help: {
      categories: "اختر بضعاً — سنمزجها.",
      mood: "كلما كان أدق، كان التطابق أفضل.",
    },
    options: {
      era: {
        Any: "أي حقبة",
        "Classic (pre-1980)": "كلاسيكي (قبل 1980)",
        "80s & 90s": "الثمانينات والتسعينات",
        "2000s": "الألفينات",
        "2010s": "عقد 2010",
        "Newest (2020+)": "الأحدث (2020+)",
      },
      popularity: { any: "أي شيء", popular: "رائج", niche: "متخصص" },
    },
    reasons: {
      match: "تطابق بنسبة {v}٪ مع ما وصفته",
      inPicks: "ضمن اختياراتك: {v}",
      rating: "تقييم عالٍ ({v}/{scale})",
      overall: "تطابق عام قوي",
    },
    domains: {},
  },
};

// Domain names/descriptions per locale (falls back to the API's English meta).
const DOMAIN_I18N: Record<Locale, Record<string, [string, string]>> = {
  en: {},
  es: {
    movies: ["Películas", "Películas de todos los géneros — de MovieLens 25M."],
    books: ["Libros", "10k de los libros más queridos, con portadas reales."],
    games: ["Juegos", "Títulos de Steam por género, etiquetas y descripción."],
    anime: ["Anime", "17k títulos de anime, según historia y ambiente."],
    music: ["Música", "Canciones según género, ánimo y energía."],
  },
  fa: {
    movies: ["فیلم‌ها", "فیلم‌هایی از هر ژانر — از MovieLens 25M."],
    books: ["کتاب‌ها", "۱۰هزار کتاب محبوب، با جلد واقعی."],
    games: ["بازی‌ها", "بازی‌های Steam بر اساس ژانر، برچسب و توضیح."],
    anime: ["انیمه", "۱۷هزار انیمه، بر اساس داستان و حال‌وهوا."],
    music: ["موسیقی", "آهنگ‌ها بر اساس ژانر، حال‌وهوا و انرژی."],
  },
  ar: {
    movies: ["أفلام", "أفلام من كل نوع — من MovieLens 25M."],
    books: ["كتب", "10 آلاف من أحب الكتب، بأغلفة حقيقية."],
    games: ["ألعاب", "عناوين Steam حسب النوع والوسوم والوصف."],
    anime: ["أنمي", "17 ألف عنوان أنمي، حسب القصة والأجواء."],
    music: ["موسيقى", "أغانٍ حسب النوع والمزاج والطاقة."],
  },
};

for (const loc of Object.keys(DOMAIN_I18N) as Locale[]) {
  dict[loc].domains = domainNames(DOMAIN_I18N[loc]);
}

export function interpolate(tpl: string, vars?: Record<string, string | number>): string {
  if (!vars) return tpl;
  return tpl.replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? `{${k}}`));
}

export interface Reason {
  code: "match" | "in_picks" | "rating" | "overall";
  value?: number | string | string[];
  scale?: number;
}

export function renderReason(r: Reason, d: (typeof dict)["en"]): string {
  switch (r.code) {
    case "match":
      return interpolate(d.reasons.match, { v: r.value as number });
    case "in_picks":
      return interpolate(d.reasons.inPicks, { v: (r.value as string[]).join(", ") });
    case "rating":
      return interpolate(d.reasons.rating, { v: r.value as number, scale: r.scale ?? 5 });
    default:
      return d.reasons.overall;
  }
}

// Translate an era/popularity option label (categories stay in their own names).
export function optionLabel(
  d: (typeof dict)["en"],
  questionId: string,
  value: string,
): string {
  if (questionId === "era") return d.options.era[value] ?? value;
  if (questionId === "popularity") return d.options.popularity[value] ?? value;
  return value;
}

// Prompt/help fall back to the API's English text when no translation exists.
export function promptFor(d: (typeof dict)["en"], id: string, fallback: string): string {
  return d.prompts[id] ?? fallback;
}
export function helpFor(d: (typeof dict)["en"], id: string, fallback: string): string {
  return id in d.help ? d.help[id] : fallback;
}
