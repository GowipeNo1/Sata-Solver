import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-outfit)", "Inter", "system-ui", "sans-serif"],
        mono: ["var(--font-geist-mono)", "ui-monospace", "monospace"],
      },
      colors: {
        // Core palette – light institutional
        surface: {
          DEFAULT: "#ffffff",
          subtle: "#f8f9fa",
          muted:  "#f1f3f5",
          border: "#e9ecef",
        },
        text: {
          primary: "#111827",
          secondary: "#374151",
          muted: "#6b7280",
          faint: "#9ca3af",
        },
        accent: {
          DEFAULT: "#2563eb",
          hover: "#1d4ed8",
          light: "#eff6ff",
          muted: "#dbeafe",
        },
        success: { DEFAULT: "#16a34a", light: "#f0fdf4", muted: "#dcfce7" },
        warning: { DEFAULT: "#d97706", light: "#fffbeb", muted: "#fef3c7" },
        danger:  { DEFAULT: "#dc2626", light: "#fef2f2", muted: "#fee2e2" },
        slate: {
          50: "#f8fafc", 100: "#f1f5f9", 200: "#e2e8f0", 300: "#cbd5e1",
          400: "#94a3b8", 500: "#64748b", 600: "#475569", 700: "#334155",
          800: "#1e293b", 900: "#0f172a", 950: "#020617",
        },
      },
      backgroundImage: {
        "grid-pattern":
          "radial-gradient(circle, #e2e8f0 1px, transparent 1px)",
        "subtle-gradient":
          "linear-gradient(135deg, #f8fafc 0%, #f1f5f9 50%, #e8f0fe 100%)",
      },
      backgroundSize: {
        "grid-sm": "24px 24px",
        "grid-md": "32px 32px",
      },
      boxShadow: {
        card: "0 1px 3px 0 rgb(0 0 0 / 0.07), 0 1px 2px -1px rgb(0 0 0 / 0.07)",
        "card-hover": "0 4px 12px 0 rgb(0 0 0 / 0.1), 0 2px 6px -2px rgb(0 0 0 / 0.08)",
        modal: "0 20px 60px -10px rgb(0 0 0 / 0.2)",
        "inner-sm": "inset 0 1px 2px rgb(0 0 0 / 0.05)",
      },
      borderRadius: {
        "2xl": "1rem",
        "3xl": "1.25rem",
      },
      animation: {
        "fade-in":     "fadeIn 0.4s ease-out both",
        "slide-up":    "slideUp 0.4s ease-out both",
        "slide-right": "slideRight 0.35s ease-out both",
        "scale-in":    "scaleIn 0.2s ease-out both",
      },
      keyframes: {
        fadeIn:     { "0%": { opacity: "0" }, "100%": { opacity: "1" } },
        slideUp:    { "0%": { opacity: "0", transform: "translateY(12px)" }, "100%": { opacity: "1", transform: "translateY(0)" } },
        slideRight: { "0%": { opacity: "0", transform: "translateX(-12px)" }, "100%": { opacity: "1", transform: "translateX(0)" } },
        scaleIn:    { "0%": { opacity: "0", transform: "scale(0.95)" }, "100%": { opacity: "1", transform: "scale(1)" } },
      },
      transitionTimingFunction: {
        "spring": "cubic-bezier(0.34, 1.56, 0.64, 1)",
        "ease-out-quart": "cubic-bezier(0.25, 1, 0.5, 1)",
      },
    },
  },
  plugins: [],
};

export default config;
