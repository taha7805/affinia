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
  options: Record<string, Record<string, string>>; // by question id -> value -> label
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
    // EN keeps each domain's own English prompts/help (empty here -> fallback).
    prompts: {},
    help: {},
    options: {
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
      mood: "Describe lo que buscas",
      era: "¿Alguna preferencia de época?",
      popularity: "¿Éxitos populares o joyas ocultas?",
      players: "¿Cuántos jugadores, normalmente?",
      playtime: "¿Cuánto debe durar una partida?",
      format: "¿Qué formato prefieres?",
      gender: "¿Para quién compras?",
      occasion: "¿Cuál es la ocasión?",
      playmode: "¿Cómo te gusta jugar?",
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
      players: { Any: "Cualquiera", "1 (solo)": "1 (en solitario)", "2": "2", "3–4": "3–4", "5+": "5+" },
      playtime: {
        Any: "Cualquiera",
        "Quick (<30m)": "Rápida (<30m)",
        "Medium (30–90m)": "Media (30–90m)",
        "Long (90m+)": "Larga (90m+)",
      },
      format: { Any: "Cualquiera", "TV Series": "Serie de TV", Movie: "Película", "OVA/Special": "OVA/Especial" },
      gender: { Any: "Cualquiera", Women: "Mujer", Men: "Hombre", Unisex: "Unisex" },
      occasion: {
        Any: "Cualquiera", Casual: "Casual", Formal: "Formal",
        Sports: "Deporte", Party: "Fiesta", Ethnic: "Étnico",
      },
      playmode: { Any: "Cualquiera", Singleplayer: "Un jugador", Multiplayer: "Multijugador", "Co-op": "Cooperativo" },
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
      mood: "توصیف کن دنبال چه چیزی هستی",
      era: "دوره‌ی خاصی مدنظرت هست؟",
      popularity: "پرطرفدارها یا گوهرهای پنهان؟",
      players: "معمولاً چند نفر بازی می‌کنید؟",
      playtime: "یک بازی چقدر طول بکشد؟",
      format: "چه فرمتی را ترجیح می‌دهی؟",
      gender: "برای چه کسی خرید می‌کنی؟",
      occasion: "برای چه مناسبتی؟",
      playmode: "چطور دوست داری بازی کنی؟",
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
      players: { Any: "فرقی ندارد", "1 (solo)": "۱ (انفرادی)", "2": "۲", "3–4": "۳–۴", "5+": "۵ به بالا" },
      playtime: {
        Any: "فرقی ندارد",
        "Quick (<30m)": "سریع (زیر ۳۰ دقیقه)",
        "Medium (30–90m)": "متوسط (۳۰–۹۰ دقیقه)",
        "Long (90m+)": "طولانی (۹۰ دقیقه به بالا)",
      },
      format: { Any: "فرقی ندارد", "TV Series": "سریال تلویزیونی", Movie: "فیلم", "OVA/Special": "OVA/ویژه" },
      gender: { Any: "فرقی ندارد", Women: "زنانه", Men: "مردانه", Unisex: "یونیسکس" },
      occasion: {
        Any: "فرقی ندارد", Casual: "روزمره", Formal: "رسمی",
        Sports: "ورزشی", Party: "مهمانی", Ethnic: "سنتی",
      },
      playmode: { Any: "فرقی ندارد", Singleplayer: "تک‌نفره", Multiplayer: "چندنفره", "Co-op": "هم‌یارانه" },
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
      mood: "صِف ما تبحث عنه",
      era: "هل لديك تفضيل لحقبة معينة؟",
      popularity: "أعمال رائجة أم جواهر خفية؟",
      players: "كم عدد اللاعبين عادةً؟",
      playtime: "كم يجب أن تستغرق اللعبة؟",
      format: "أي صيغة تفضّل؟",
      gender: "لِمَن تتسوّق؟",
      occasion: "ما المناسبة؟",
      playmode: "كيف تحب أن تلعب؟",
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
      players: { Any: "أي عدد", "1 (solo)": "1 (فردي)", "2": "2", "3–4": "3–4", "5+": "5+" },
      playtime: {
        Any: "أي مدة",
        "Quick (<30m)": "سريعة (أقل من 30 د)",
        "Medium (30–90m)": "متوسطة (30–90 د)",
        "Long (90m+)": "طويلة (أكثر من 90 د)",
      },
      format: { Any: "أي صيغة", "TV Series": "مسلسل تلفزيوني", Movie: "فيلم", "OVA/Special": "OVA/خاص" },
      gender: { Any: "الكل", Women: "نساء", Men: "رجال", Unisex: "للجنسين" },
      occasion: {
        Any: "أي مناسبة", Casual: "كاجوال", Formal: "رسمي",
        Sports: "رياضي", Party: "حفلة", Ethnic: "تقليدي",
      },
      playmode: { Any: "أي نمط", Singleplayer: "فردي", Multiplayer: "متعدد اللاعبين", "Co-op": "تعاوني" },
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
    boardgames: ["Juegos de mesa", "Juegos de mesa según jugadores, duración y tema."],
    anime: ["Anime", "17k títulos de anime, según historia y ambiente."],
    music: ["Música", "Canciones según género, ánimo y energía."],
    fashion: ["Moda", "Ropa y accesorios a la medida de tu estilo."],
  },
  fa: {
    movies: ["فیلم‌ها", "فیلم‌هایی از هر ژانر — از MovieLens 25M."],
    books: ["کتاب‌ها", "۱۰هزار کتاب محبوب، با جلد واقعی."],
    games: ["بازی‌ها", "بازی‌های Steam بر اساس ژانر، برچسب و توضیح."],
    boardgames: ["بازی‌های رومیزی", "بازی‌های رومیزی بر اساس تعداد بازیکن، مدت و تم."],
    anime: ["انیمه", "۱۷هزار انیمه، بر اساس داستان و حال‌وهوا."],
    music: ["موسیقی", "آهنگ‌ها بر اساس ژانر، حال‌وهوا و انرژی."],
    fashion: ["مد و پوشاک", "لباس و اکسسوری متناسب با استایل تو."],
  },
  ar: {
    movies: ["أفلام", "أفلام من كل نوع — من MovieLens 25M."],
    books: ["كتب", "10 آلاف من أحب الكتب، بأغلفة حقيقية."],
    games: ["ألعاب", "عناوين Steam حسب النوع والوسوم والوصف."],
    boardgames: ["ألعاب الطاولة", "ألعاب الطاولة حسب اللاعبين والمدة والطابع."],
    anime: ["أنمي", "17 ألف عنوان أنمي، حسب القصة والأجواء."],
    music: ["موسيقى", "أغانٍ حسب النوع والمزاج والطاقة."],
    fashion: ["أزياء", "ملابس وإكسسوارات تناسب أسلوبك."],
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

// Translate a single-select option label by question id (categories/genres
// stay in their own names — they have no entry in options).
export function optionLabel(
  d: (typeof dict)["en"],
  questionId: string,
  value: string,
): string {
  return d.options[questionId]?.[value] ?? value;
}

// Prompt/help fall back to the API's English text when no translation exists.
export function promptFor(d: (typeof dict)["en"], id: string, fallback: string): string {
  return d.prompts[id] ?? fallback;
}
export function helpFor(d: (typeof dict)["en"], id: string, fallback: string): string {
  return id in d.help ? d.help[id] : fallback;
}
