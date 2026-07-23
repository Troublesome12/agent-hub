import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AgentHub — A Play Store for AI Agents",
  description: "Browse ~100 profession-based AI agents, each with specialized sub-agents.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen">
        <header className="border-b border-black/10 px-6 py-4">
          <a href="/" className="text-lg font-semibold tracking-tight">
            AgentHub
          </a>
        </header>
        <main className="mx-auto max-w-5xl px-4 py-8">{children}</main>
      </body>
    </html>
  );
}
