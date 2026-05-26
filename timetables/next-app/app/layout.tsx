import type { Metadata } from "next";
import { Outfit } from "next/font/google";
import "./globals.css";
import Header from "./components/Header";

const outfit = Outfit({
  subsets: ["latin"],
  variable: "--font-outfit",
  weight: ["300", "400", "500", "600", "700", "800"],
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    template: "%s | SATA Timetable Hub",
    default: "SATA Timetable Hub – SRM University",
  },
  description:
    "Institutional timetable management system for SRM University. Schedule, view, and manage academic timetables with precision.",
  keywords: ["timetable", "SRM University", "academic scheduler", "SATA"],
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${outfit.variable} h-full`}>
      <body className="min-h-full flex flex-col" style={{ background: "var(--bg-color)", color: "var(--text-main)" }}>
        <Header />
        {children}
      </body>
    </html>
  );
}
