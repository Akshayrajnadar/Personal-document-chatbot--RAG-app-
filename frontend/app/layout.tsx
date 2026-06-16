import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "RAG Chat Frontend",
  description: "Upload PDF and chat with your document"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
