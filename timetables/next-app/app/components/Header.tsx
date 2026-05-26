"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const nav = [
  { href: "/",          label: "Home" },
  { href: "/dashboard", label: "Dashboard" },
  { href: "/editor",    label: "Editor" },
  { href: "/setup",     label: "Setup" },
  { href: "/sections",  label: "Sections" },
  { href: "/rooms",     label: "Rooms" },
];

export default function Header() {
  const path = usePathname();

  return (
    <header
      style={{
        background: "rgba(13,17,23,0.85)",
        backdropFilter: "blur(16px)",
        WebkitBackdropFilter: "blur(16px)",
        borderBottom: "1px solid rgba(48,54,61,0.9)",
        position: "sticky",
        top: 0,
        zIndex: 50,
      }}
    >
      <div
        style={{
          maxWidth: "1200px",
          margin: "0 auto",
          padding: "0 1.5rem",
          height: "60px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "1rem",
        }}
      >
        {/* Brand */}
        <Link
          href="/"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "0.6rem",
            textDecoration: "none",
            color: "var(--text-heading)",
            fontWeight: 700,
            fontSize: "1.1rem",
            letterSpacing: "-0.01em",
          }}
        >
          <span style={{ fontSize: "1.4rem" }}>🗓️</span>
          <span>SATA&nbsp;<span style={{ color: "var(--primary)" }}>Hub</span></span>
        </Link>

        {/* Nav links */}
        <nav style={{ display: "flex", gap: "0.25rem" }}>
          {nav.map(({ href, label }) => {
            const active = href === "/" ? path === "/" : path.startsWith(href);
            return (
              <Link
                key={href}
                href={href}
                style={{
                  padding: "0.35rem 0.85rem",
                  borderRadius: "var(--radius-md)",
                  fontSize: "0.875rem",
                  fontWeight: active ? 600 : 400,
                  textDecoration: "none",
                  color: active ? "var(--primary)" : "var(--text-muted)",
                  background: active ? "rgba(129,140,248,0.12)" : "transparent",
                  transition: "all 0.2s ease",
                }}
              >
                {label}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
