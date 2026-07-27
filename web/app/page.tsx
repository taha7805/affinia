import { HomeContent } from "@/components/HomeContent";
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

  return <HomeContent domains={domains} error={error} />;
}
