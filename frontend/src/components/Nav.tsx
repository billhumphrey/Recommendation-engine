"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { clearToken } from "@/lib/api";

export default function Nav() {
  const pathname = usePathname();
  const router = useRouter();

  const links = [
    { href: "/dashboard", label: "Dashboard" },
    { href: "/recommendations", label: "Recommendations" },
    { href: "/items", label: "Items" },
    { href: "/experiments", label: "A/B Tests" },
    { href: "/profile", label: "Profile" },
  ];

  function logout() {
    clearToken();
    router.push("/login");
  }

  return (
    <nav className="border-b border-gray-200 bg-white">
      <div className="max-w-5xl mx-auto px-4 py-3 flex items-center justify-between">
        <Link href="/" className="font-bold text-lg text-brand">RecoEngine</Link>
        <div className="flex gap-6 items-center text-sm">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className={pathname === l.href ? "font-semibold text-brand" : "text-gray-600 hover:text-brand"}
            >
              {l.label}
            </Link>
          ))}
          <button onClick={logout} className="text-gray-400 hover:text-red-500 text-sm">
            Log out
          </button>
        </div>
      </div>
    </nav>
  );
}
