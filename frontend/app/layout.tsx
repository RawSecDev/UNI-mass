import type { Metadata } from "next";

import { AuthGate } from "@/components/auth-gate";
import { ThemeScript } from "@/components/theme";
import { Sidenav } from "@/components/sidenav";
import { Topbar } from "@/components/topbar";
import "./globals.css";

export const metadata: Metadata = {
  title: "UNI-MASS",
  description: "University Management, Appraisal & Services Suite",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-um-theme="dark" suppressHydrationWarning>
      <body>
        <ThemeScript />
        <AuthGate>
          <div className="um-shell">
            <Sidenav />
            <div style={{ flex: 1, minWidth: 0 }}>
              <Topbar />
              {children}
            </div>
          </div>
        </AuthGate>
      </body>
    </html>
  );
}
