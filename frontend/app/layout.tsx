import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = { title: "DukaanSaathi", description: "Voice-first kirana credit ledger" };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
