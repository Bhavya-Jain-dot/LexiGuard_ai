"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BarChart3, FileSearch, Files, GitCompareArrows, LayoutDashboard, Scale, Search, ShieldCheck } from "lucide-react";
import type { ReactNode } from "react";
import { UploadContract } from "./upload-contract";

const links = [
  ["Dashboard", "/", LayoutDashboard],
  ["Contracts", "/documents", Files],
  ["Semantic search", "/search", Search],
  ["Compare versions", "/compare", GitCompareArrows],
  ["Evaluation", "/evaluation", BarChart3],
] as const;

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  return <div className="min-h-screen lg:grid lg:grid-cols-[248px_1fr]">
    <aside className="border-r border-slate-200 bg-white px-4 py-5 lg:fixed lg:inset-y-0 lg:w-[248px]">
      <Link href="/" className="mb-9 flex items-center gap-3 px-2"><span className="grid h-9 w-9 place-items-center rounded-xl bg-navy text-white"><Scale size={20} /></span><span><span className="block text-base font-bold tracking-tight text-navy">LexiGuard</span><span className="block text-[10px] font-bold uppercase tracking-[.2em] text-teal">AI Intelligence</span></span></Link>
      <nav className="space-y-1">{links.map(([label, href, Icon]) => <Link key={href} href={href} className={`nav-link ${pathname === href ? "nav-link-active" : ""}`}><Icon size={18}/>{label}</Link>)}</nav>
      <div className="mt-8 rounded-2xl bg-slate-50 p-4"><div className="mb-2 flex items-center gap-2 text-sm font-semibold text-navy"><ShieldCheck size={16} className="text-teal"/>Evidence-first review</div><p className="text-xs leading-5 text-slate-500">Every finding links back to detected contract language. Always obtain qualified legal review.</p></div>
      <div className="mt-8 border-t border-slate-100 px-2 pt-5"><div className="flex items-center gap-3"><span className="grid h-8 w-8 place-items-center rounded-full bg-teal/10 text-xs font-bold text-teal">BJ</span><span className="text-sm"><b className="block font-semibold text-slate-700">Demo workspace</b><span className="text-xs text-slate-400">Reviewer</span></span></div></div>
    </aside>
    <main className="min-w-0 px-4 py-5 sm:px-7 lg:col-start-2 lg:px-10 lg:py-8">
      <header className="mb-7 flex items-center justify-between gap-4"><div className="flex items-center gap-2 text-sm text-slate-500"><FileSearch size={17} className="text-teal"/><span>Contract intelligence workspace</span></div><UploadContract /></header>
      {children}
    </main>
  </div>;
}
