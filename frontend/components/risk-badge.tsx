import type { Severity } from "@/lib/types";

const styles: Record<Severity, string> = { low: "bg-emerald-50 text-emerald-700 ring-emerald-600/15", medium: "bg-amber-50 text-amber-700 ring-amber-600/15", high: "bg-orange-50 text-orange-700 ring-orange-600/15", critical: "bg-rose-50 text-rose-700 ring-rose-600/15" };
export function RiskBadge({ severity }: { severity: Severity }) { return <span className={`inline-flex rounded-full px-2 py-1 text-[10px] font-bold uppercase tracking-wider ring-1 ring-inset ${styles[severity]}`}>{severity}</span>; }
