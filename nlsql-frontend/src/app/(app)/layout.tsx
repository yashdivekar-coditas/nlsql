import React from "react";
import { TopNav } from "@/components/shared/TopNav";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col bg-background">
      <TopNav />
      <main className="flex-1 flex flex-col min-h-0">{children}</main>
    </div>
  );
}
