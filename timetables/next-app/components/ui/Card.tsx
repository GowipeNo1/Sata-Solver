// ── UI: Card component (used in Home page) ─────────────────────────────────────
import { cn } from "@/utils/cn";
import Link from "next/link";


export interface CardProps {
  href: string;
  icon: React.ReactNode;
  label: string;
}

export const Card = ({ href, icon, label }: CardProps) => (
  <Link
    href={href}
    className={cn(
      "group flex flex-col items-center justify-center rounded-lg p-6 text-center transition-colors hover:bg-surface-muted hover:border-accent border border-border bg-surface-subtle shadow-card",
    )}
  >
    <div className="text-3xl mb-3 transition-transform group-hover:scale-105">{icon}</div>
    <span className="font-medium text-text-primary">{label}</span>
  </Link>
);
