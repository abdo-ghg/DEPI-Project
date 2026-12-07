import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Sanad · CX & market intelligence",
  description:
    "Customer support, copilot review and market intelligence for financial services teams.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
