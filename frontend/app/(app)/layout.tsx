import { Navbar } from "@/components/navbar";
import { Sidebar } from "@/components/sidebar";

// Route protection itself lives in middleware.ts (redirects unauthenticated
// requests before this layout even renders) — this layout just owns the
// authenticated shell (navbar + sidebar).
export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
