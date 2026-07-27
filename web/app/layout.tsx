import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-sans" });

export const metadata: Metadata = {
  title: "OmniRec — Multi-Domain Recommender",
  description:
    "Pick a domain, answer a few questions, and get explainable, personalized recommendations across movies, books, music and more.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="font-sans">
        <div className="mx-auto flex min-h-screen max-w-6xl flex-col px-5 py-8 sm:px-8">
          <header className="mb-10 flex items-center justify-between">
            <a href="/" className="group flex items-center gap-2.5">
              <span className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-indigo-500 to-rose-500 text-lg font-bold shadow-lg">
                ✦
              </span>
              <span className="text-lg font-semibold tracking-tight">
                Omni<span className="text-indigo-400">Rec</span>
              </span>
            </a>
            <a
              href="https://github.com"
              className="text-sm text-white/50 transition-colors hover:text-white"
            >
              GitHub ↗
            </a>
          </header>
          <main className="flex-1">{children}</main>
          <footer className="mt-16 border-t border-white/5 pt-6 text-center text-xs text-white/40">
            Two-stage recommender · Sentence-Transformers + FAISS · Learning-to-Rank ·
            Explainable by design
          </footer>
        </div>
      </body>
    </html>
  );
}
