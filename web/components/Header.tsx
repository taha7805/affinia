"use client";

import Link from "next/link";
import { LogoMark, Wordmark } from "./Logo";
import { LanguageSwitcher } from "./LanguageSwitcher";

export function Header() {
  return (
    <header className="mb-10 flex items-center justify-between">
      <Link href="/" className="flex items-center gap-2.5">
        <LogoMark size={34} />
        <Wordmark />
      </Link>
      <div className="flex items-center gap-3">
        <LanguageSwitcher />
        <a
          href="https://github.com"
          className="text-sm text-white/50 transition-colors hover:text-white"
        >
          GitHub ↗
        </a>
      </div>
    </header>
  );
}
