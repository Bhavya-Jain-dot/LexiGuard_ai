"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AlertTriangle, ArrowRight, Clock3, FileText, ShieldCheck } from "lucide-react";
import { getDashboard, getDocuments } from "@/lib/api";
import type { DashboardStats, DocumentAnalysis } from "@/lib/types";
import { RiskBadge } from "./risk-badge";

const chartColors = ["#0f766e", "#14b8a6", "#65a30d", "#f59e0b", "#6366f1", "#e11d48"];
function EmptyChart({ text }: { text: string }) { return <div className="grid h-full place-items-center text-center text-sm text-slate-400">{text}</div>; }

export function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null); const [documents, setDocuments] = useState<DocumentAnalysis[]>([]); const [failed, setFailed] = useState(false);
  useEffect(() => { Promise.all([getDashboard(), getDocuments()]).then(([dashboard, docs]) => { setStats(dashboard); setDocuments(docs); }).catch(() => setFailed(true)); }, []);
  if (failed) return <div className="panel p-8 text-center"><AlertTriangle className="mx-auto mb-3 text-amber-500"/><h2 className="font-bold text-navy">The API is not reachable</h2><p className="mt-2 text-sm text-slate-500">Start the FastAPI server on port 8000, then refresh this page.</p></div>;
  const cards = [
    ["Contracts analyzed", stats?.total_contracts ?? 0, FileText, "All reviewed documents"],
    ["Average risk score", `${stats?.average_risk_score ?? 0}/100`, AlertTriangle, "Lower is better"],
    ["Average processing", `${stats?.average_processing_seconds ?? 0}s`, Clock3, "Extraction to completed review"],
    ["Completion rate", `${stats?.review_completion_rate ?? 0}%`, ShieldCheck, "Completed analysis jobs"],
  ];
  const categoryData = Object.entries(stats?.categories ?? {}).map(([name, value]) => ({ name, value }));
  const clauseData = Object.entries(stats?.clause_frequency ?? {}).map(([name, value]) => ({ name: name.replace("Limitation of ", ""), value }));
  return <>
    <section className="mb-7 flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><p className="label text-teal">Overview</p><h1 className="mt-1 text-3xl font-bold tracking-tight text-navy">Legal intelligence, in focus.</h1><p className="mt-2 max-w-xl text-sm leading-6 text-slate-500">Track your contract portfolio, surface risky language, and keep every finding tied to source evidence.</p></div><Link href="/documents" className="secondary-button">View contract library <ArrowRight size={16}/></Link></section>
    <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{cards.map(([title, value, Icon, note]) => { const IconType = Icon as typeof FileText; return <div className="panel p-5" key={title as string}><div className="mb-5 flex items-start justify-between"><span className="grid h-9 w-9 place-items-center rounded-xl bg-teal/10 text-teal"><IconType size={18}/></span><span className="text-xs text-slate-400">{note as string}</span></div><p className="text-2xl font-bold text-navy">{value as string | number}</p><p className="mt-1 text-sm text-slate-500">{title as string}</p></div>; })}</section>
    <section className="mt-5 grid gap-5 xl:grid-cols-[1.35fr_.85fr]"><div className="panel p-5"><div className="mb-5"><p className="font-bold text-navy">Clause coverage</p><p className="mt-1 text-xs text-slate-500">Most frequently detected provisions across the library</p></div><div className="h-64">{clauseData.length ? <ResponsiveContainer width="100%" height="100%"><BarChart data={clauseData} margin={{ left: -18 }}><XAxis dataKey="name" tick={{ fontSize: 11, fill: "#64748b" }} interval={0} angle={-18} textAnchor="end" height={54}/><YAxis allowDecimals={false} tick={{ fontSize: 11 }}/><Tooltip cursor={{ fill: "#f1f5f9" }}/><Bar dataKey="value" radius={[6,6,0,0]} fill="#0f766e"/></BarChart></ResponsiveContainer> : <EmptyChart text="Analyze your first contract to see clause coverage."/>}</div></div><div className="panel p-5"><div className="mb-5"><p className="font-bold text-navy">Document mix</p><p className="mt-1 text-xs text-slate-500">Detected contract categories</p></div><div className="h-64">{categoryData.length ? <ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={categoryData} dataKey="value" nameKey="name" innerRadius={55} outerRadius={84} paddingAngle={3}>{categoryData.map((entry, index) => <Cell key={entry.name} fill={chartColors[index % chartColors.length]}/>)}</Pie><Tooltip/></PieChart></ResponsiveContainer> : <EmptyChart text="Your category distribution will appear here."/>}</div></div></section>
    <section className="panel mt-5 overflow-hidden"><div className="flex items-center justify-between border-b border-slate-100 px-5 py-4"><div><p className="font-bold text-navy">Recent contract reviews</p><p className="mt-1 text-xs text-slate-500">Latest completed analyses</p></div><Link href="/documents" className="text-sm font-semibold text-teal hover:underline">See all</Link></div>{documents.length ? <div className="divide-y divide-slate-100">{documents.slice(0, 5).map(document => <Link href={`/documents/${document.id}`} className="flex items-center gap-4 px-5 py-4 transition hover:bg-slate-50" key={document.id}><span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-slate-100 text-slate-500"><FileText size={17}/></span><div className="min-w-0 flex-1"><p className="truncate text-sm font-semibold text-slate-700">{document.filename}</p><p className="mt-0.5 text-xs text-slate-400">{document.category} · {document.clauses.length} clauses detected</p></div><RiskBadge severity={document.risk_score >= 70 ? "critical" : document.risk_score >= 40 ? "high" : document.risk_score >= 15 ? "medium" : "low"}/><span className="hidden text-sm font-semibold text-slate-600 sm:block">{document.risk_score}/100</span><ArrowRight size={16} className="text-slate-400"/></Link>)}</div> : <div className="px-5 py-12 text-center text-sm text-slate-500">No contracts yet. Use <b>Analyze contract</b> to begin a review.</div>}</section>
  </>;
}
