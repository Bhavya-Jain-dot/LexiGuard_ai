import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "LexiGuard AI | Legal Intelligence",
  description: "Evidence-first contract review and legal document intelligence.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
