export function LogoMark({ size = 32 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden
    >
      <defs>
        <linearGradient id="affinia-g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#6366f1" />
          <stop offset="0.5" stopColor="#a855f7" />
          <stop offset="1" stopColor="#ec4899" />
        </linearGradient>
      </defs>
      <rect width="32" height="32" rx="9" fill="url(#affinia-g)" />
      {/* two overlapping rings = affinity / a match between you and an item */}
      <circle cx="13" cy="16" r="6.2" fill="none" stroke="white" strokeWidth="2" opacity="0.95" />
      <circle cx="19" cy="16" r="6.2" fill="none" stroke="white" strokeWidth="2" opacity="0.8" />
    </svg>
  );
}

export function Wordmark() {
  return (
    <span className="text-lg font-semibold tracking-tight">
      Affin<span className="bg-gradient-to-r from-indigo-400 to-rose-400 bg-clip-text text-transparent">ia</span>
    </span>
  );
}
