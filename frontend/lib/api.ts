import axios from "axios";
import type { Comparison, DashboardStats, DocumentAnalysis, SearchResult } from "./types";

const api = axios.create({ baseURL: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1", timeout: 60_000 });
export const getDashboard = async () => (await api.get<DashboardStats>("/dashboard")).data;
export const getDocuments = async () => (await api.get<DocumentAnalysis[]>("/documents")).data;
export const getDocument = async (id: string) => (await api.get<DocumentAnalysis>(`/documents/${id}`)).data;
export const analyzeFiles = async (files: File[]) => { const form = new FormData(); files.forEach((file) => form.append("files", file)); return (await api.post<DocumentAnalysis[]>("/documents/analyze", form)).data; };
export const askQuestion = async (id: string, question: string) => (await api.post<{ answer: string; grounded: boolean; citations: { clause_id?: string; quote: string; page?: number }[] }>(`/documents/${id}/questions`, { question })).data;
export const searchDocuments = async (query: string) => (await api.get<SearchResult[]>("/search", { params: { query } })).data;
export const compareDocuments = async (baseline_id: string, revised_id: string) => (await api.post<Comparison>("/compare", { baseline_id, revised_id })).data;
export const runEvaluation = async (records: { text: string; expected_clauses: string[]; expected_risks: string[] }[]) => (await api.post<{ records: number; clause_precision: number; clause_recall: number; clause_f1: number; risk_accuracy: number; missing_clause_accuracy: number; average_latency_ms: number; throughput_docs_per_second: number }>("/evaluation/run", { records })).data;
export const exportUrl = (id: string, format: "pdf" | "xlsx" | "json" | "md") => `${api.defaults.baseURL}/documents/${id}/export/${format}`;
