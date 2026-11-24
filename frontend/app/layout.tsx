import type { Metadata } from "next";

import { ThemeScript } from "@/components/theme";
import { Sidenav } from "@/components/sidenav";
import "./globals.css";

export const metadata: Metadata = {
  title: "UNI-MASS",
  description: "University Management, Appraisal & Services Suite",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-uaf-theme="dark" suppressHydrationWarning>
      <body>
        <ThemeScript />
        <div className="uaf-shell">
          <Sidenav />
          {children}
        </div>
      </body>
    </html>
  );
}
