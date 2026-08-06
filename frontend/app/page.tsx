import Link from "next/link";
import { buttonVariants } from "@/components/ui/button";

export default function LandingPage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 px-6 text-center">
      <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
        Know what you&apos;re spending on LLMs.
        <br />
        In 3 lines of code.
      </h1>
      <p className="max-w-xl text-muted-foreground">
        Real-time cost tracking for OpenAI, Anthropic, and Gemini — with budget alerts on Slack,
        Discord, and email.
      </p>
      <div className="flex gap-3">
        <Link href="/login" className={buttonVariants({ variant: "default" })}>
          Get started
        </Link>
        <a
          href="https://github.com/limaaa11/sas"
          target="_blank"
          rel="noreferrer"
          className={buttonVariants({ variant: "outline" })}
        >
          View on GitHub
        </a>
      </div>
    </main>
  );
}
