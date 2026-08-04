"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { AnimatePresence, motion } from "framer-motion";
import { AlertCircle, FileUp, LoaderCircle, Upload, X } from "lucide-react";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { analyzeFiles } from "@/lib/api";

const schema = z.object({ files: z.array(z.instanceof(File)).min(1, "Choose at least one contract.") });
type UploadValues = z.infer<typeof schema>;

export function UploadContract() {
  const [open, setOpen] = useState(false); const [error, setError] = useState(""); const [dragging, setDragging] = useState(false);
  const input = useRef<HTMLInputElement>(null); const router = useRouter();
  const { handleSubmit, setValue, watch, formState: { errors, isSubmitting }, reset } = useForm<UploadValues>({ resolver: zodResolver(schema), defaultValues: { files: [] } });
  const selected = watch("files");
  const close = () => { if (!isSubmitting) { setOpen(false); setError(""); reset(); } };
  const chooseFiles = (fileList: FileList | null) => {
    const files = Array.from(fileList ?? []);
    if (!files.length) return;
    setError("");
    setValue("files", files, { shouldValidate: true, shouldDirty: true });
  };
  const submit = async (values: UploadValues) => { try { setError(""); const results = await analyzeFiles(values.files); close(); router.push(results.length === 1 ? `/documents/${results[0].id}` : "/documents"); router.refresh(); } catch (err: unknown) { const apiError = err as { response?: { data?: { detail?: string } }; message?: string }; setError(apiError.response?.data?.detail ?? apiError.message ?? "Analysis could not be completed."); } };
  return <>
    <button className="primary-button" onClick={() => setOpen(true)}><Upload size={17}/>Analyze contract</button>
    <AnimatePresence>{open && <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="fixed inset-0 z-50 grid place-items-center bg-navy/35 p-4" onMouseDown={close}>
      <motion.form initial={{ y: 16, opacity: 0 }} animate={{ y: 0, opacity: 1 }} exit={{ y: 16, opacity: 0 }} onSubmit={handleSubmit(submit)} onMouseDown={(event) => event.stopPropagation()} className="w-full max-w-xl rounded-3xl bg-white p-6 shadow-2xl sm:p-8">
        <div onDragOver={(event) => { event.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); chooseFiles(event.dataTransfer.files); }} className={`rounded-2xl border-2 border-dashed p-9 text-center transition ${dragging ? "border-teal bg-teal/5" : "border-slate-200 bg-slate-50 hover:border-teal/50"}`}>
          <FileUp className="mx-auto mb-3 text-teal" size={28}/><p className="font-semibold text-slate-700">Drop a contract here</p><p className="mt-1 text-xs text-slate-500">or select a PDF, Word document, image, spreadsheet, or plain text file.</p>
          <button type="button" onClick={() => input.current?.click()} className="secondary-button mt-4">Choose files</button>
          <input ref={input} type="file" multiple accept=".pdf,.docx,.txt,.md,.csv,.png,.jpg,.jpeg,.tiff,text/plain,text/csv,text/markdown,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,image/png,image/jpeg,image/tiff" className="hidden" onChange={(event) => { chooseFiles(event.target.files); event.currentTarget.value = ""; }}/>
        </div>
        {selected.length ? <div className="mt-3 rounded-xl border border-emerald-100 bg-emerald-50 px-3 py-3 text-sm text-emerald-800"><b>{selected.length} file{selected.length === 1 ? "" : "s"} selected:</b> {selected.map(file => file.name).join(", ")}</div> : <p className="mt-3 text-center text-xs text-slate-400">Step 1: choose a file. Step 2: click “Start review”.</p>}
        {errors.files?.message && <p className="mt-3 flex items-center gap-2 text-sm text-rose-600"><AlertCircle size={15}/>{String(errors.files.message)}</p>}
        {error && <p className="mt-3 flex items-center gap-2 rounded-lg bg-rose-50 p-3 text-sm text-rose-700"><AlertCircle size={15}/>{error}</p>}
        <div className="mt-6 flex justify-end gap-3"><button type="button" className="secondary-button" onClick={close}>Cancel</button><button disabled={isSubmitting} className="primary-button" type="submit">{isSubmitting ? <LoaderCircle className="animate-spin" size={16}/> : <Upload size={16}/>} {isSubmitting ? "Analyzing…" : "Start review"}</button></div>
      </motion.form>
    </motion.div>}</AnimatePresence>
  </>;
}
