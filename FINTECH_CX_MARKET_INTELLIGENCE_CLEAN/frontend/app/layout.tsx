import type { Metadata } from "next";
import { PreferencesProvider } from "@/lib/preferences";
import "./globals.css";

export const metadata: Metadata = {
  title: "FinPulse · منصة خدمة العملاء والذكاء المالي",
  description:
    "منصة دعم العملاء الذكية، مراجعة الموظفين، وتحليلات الأقساط والأرباح.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ar" dir="rtl">
      <body>
        <PreferencesProvider>{children}</PreferencesProvider>
      </body>
    </html>
  );
}
