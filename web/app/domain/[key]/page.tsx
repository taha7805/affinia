import { notFound } from "next/navigation";
import { OnboardingFlow } from "@/components/OnboardingFlow";
import { getQuestions } from "@/lib/api";

export default async function DomainPage({
  params,
}: {
  params: { key: string };
}) {
  let data;
  try {
    data = await getQuestions(params.key);
  } catch {
    notFound();
  }

  return <OnboardingFlow domain={data.domain} questions={data.questions} />;
}
