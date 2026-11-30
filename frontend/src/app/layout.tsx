import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ZirconAI Platform",
  description: "Unified technology operations, projects and intelligent delivery by ZirconAI.",
  applicationName: "ZirconAI"
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="fr"><body>{children}</body></html>;
}
