import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Story Forge",
  description: "Autonomous story generation with Character Anchors and Agent Continuator",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="cs">
      <body>
        <header className="header">
          <div className="container header-inner">
            <a href="/" className="logo">AI Story Forge</a>
            <nav>
              <a href="/">Dashboard</a>
              <a href="/series">Série</a>
              <a href="/stories">Příběhy</a>
            </nav>
          </div>
        </header>
        <main className="container main">{children}</main>
      </body>
    </html>
  );
}
