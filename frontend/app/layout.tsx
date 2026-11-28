import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "DocuSentinel",
  description: "Evidence-first document intelligence and compliance workspace",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
