"use client";

import Link from "next/link";
import { FileText, Filter, LoaderCircle, Search } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { getDocuments } from "@/lib/api";
import type { DocumentAnalysis } from "@/lib/types";
import { RiskBadge } from "./risk-badge";

const severity = (score: number) => score >= 70 ? "critical" : score >= 40 ? "high" : score >= 15 ? "medium" : "low" as const;
export function DocumentsLibrary() {
  const [documents, setDocuments] = useState<DocumentAnalysis[]>([]); const [query, setQuery] = useState(""); const [loading, setLoading] = useState(true);
  useEffect(() => { getDocuments().then(setDocuments).finally(() => setLoading(false)); }, []);
  const shown = useMemo(() => documents.filter(document => `${document.filename} ${document.category}`.toLowerCase().includes(query.toLowerCase())), [documents, query]);
  return <><section className="mb-7"><p className="label text-teal">Repository</p><h1 className="mt-1 text-3xl font-bold tracking-tight text-navy">Contract library</h1><p className="mt-2 text-sm text-slate-500">A searchable record of completed reviews and their evidence-based findings.</p></section><div className="panel overflow-hidden"><div className="flex flex-col justify-between gap-3 border-b border-slate-100 p-4 sm:flex-row"><label className="flex max-w-md flex-1 items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-slate-400"><Search size={16}/><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Filter by name or category…" className="w-full bg-transparent text-sm text-slate-700 outline-none"/></label><span className="flex items-center gap-2 text-xs text-slate-500"><Filter size={14}/>{shown.length} shown</span></div>{loading ? <div className="grid h-56 place-items-center text-slate-400"><LoaderCircle className="animate-spin"/></div> : shown.length ? <div className="divide-y divide-slate-100">{shown.map(document => <Link key={document.id} href={`/documents/${document.id}`} className="grid gap-3 px-5 py-4 transition hover:bg-slate-50 sm:grid-cols-[minmax(0,1fr)_160px_100px_80px] sm:items-center"><div className="flex min-w-0 items-center gap-3"><span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-teal/10 text-teal"><FileText size={18}/></span><div className="min-w-0"><p className="truncate text-sm font-semibold text-slate-700">{document.filename}</p><p className="mt-1 text-xs text-slate-400">{new Date(document.created_at).toLocaleDateString()} · {document.page_count} page{document.page_count === 1 ? "" : "s"}</p></div></div><span className="text-sm text-slate-600">{document.category}</span><RiskBadge severity={severity(document.risk_score)}/><span className="text-sm font-bold text-navy">{document.risk_score}/100</span></Link>)}</div> : <div className="px-5 py-14 text-center"><FileText className="mx-auto mb-3 text-slate-300"/><p className="font-semibold text-slate-600">No matching contracts</p><p className="mt-1 text-sm text-slate-400">Upload a supported contract to populate the library.</p></div>}</div></>;
}
