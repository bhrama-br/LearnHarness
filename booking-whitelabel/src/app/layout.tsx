import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Booking Whitelabel",
  description: "Painel white-label para configurar agentes telefonicos de reserva.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
