import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Download, ExternalLink, RefreshCw, Trash2 } from "lucide-react";
import { api } from "../services/api";
import { EmptyState, ErrorState, LoadingState, PageHeader, StatusBadge } from "../components/Common";

export default function History() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState({ page: 1, page_size: 10, search: "", document_type: "", processing_status: "", review_status: "" });
  const [selected, setSelected] = useState([]);
  const [actionState, setActionState] = useState("");
  const [reprocessingId, setReprocessingId] = useState(null);
  const navigate = useNavigate();
  const load = () => api.documents(filters).then(setData).catch((e) => setError(e.message));
  useEffect(() => { load(); }, [filters]);
  const exportUrl = async (ids, format) => {
    const response = await api.batchExport(ids, format);
    const blob = await response.blob();
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = `unfold-documents.${format === "xlsx" ? "xlsx" : format}`;
    link.click();
    URL.revokeObjectURL(link.href);
  };
  const reprocess = async (id) => {
    setReprocessingId(id);
    setActionState("");
    try {
      await api.reprocess(id);
      setActionState("Document reprocessed successfully.");
      load();
    } catch (e) {
      setActionState(e.message);
    } finally {
      setReprocessingId(null);
    }
  };
  const remove = async (id) => { if (!window.confirm("Delete this document and its managed files?")) return; try { await api.deleteDocument(id); load(); } catch (e) { setError(e.message); } };
  return <>
    <PageHeader eyebrow="Library" title="Document history" description="Search, filter and manage processed documents."
      actions={selected.length ? <button className="button" onClick={() => exportUrl(selected, "xlsx")}><Download size={16}/>Batch XLSX</button> : null} />
    {error && <ErrorState error={error}/>}
    {actionState && <div className={actionState.toLowerCase().includes("success") ? "success-panel" : "error-panel"}>{actionState}</div>}
    <div className="filters">
      <input placeholder="Search filename" value={filters.search} onChange={(e) => setFilters({ ...filters, search: e.target.value, page: 1 })}/>
      <select value={filters.document_type} onChange={(e) => setFilters({ ...filters, document_type: e.target.value, page: 1 })}><option value="">All categories</option><option>Invoice</option><option>Receipt</option><option>General document</option></select>
      <select value={filters.processing_status} onChange={(e) => setFilters({ ...filters, processing_status: e.target.value, page: 1 })}><option value="">All processing statuses</option><option>processed</option><option>needs_review</option><option>failed</option></select>
      <select value={filters.review_status} onChange={(e) => setFilters({ ...filters, review_status: e.target.value, page: 1 })}><option value="">All review statuses</option><option>not_reviewed</option><option>reviewed</option><option>approved</option></select>
    </div>
    {!data ? <LoadingState/> : data.items.length === 0 ? <EmptyState title="No matching documents" text="Change filters or upload a document."/> :
      <div className="table-wrap history-table"><table><thead><tr><th><input type="checkbox" aria-label="Select all" onChange={(e) => setSelected(e.target.checked ? data.items.map((d) => d.id) : [])}/></th><th>Filename</th><th>Category</th><th>Upload date</th><th>Processing</th><th>Review</th><th>Duration</th><th>Actions</th></tr></thead>
      <tbody>{data.items.map((d) => <tr key={d.id}><td><input type="checkbox" checked={selected.includes(d.id)} onChange={(e) => setSelected(e.target.checked ? [...selected,d.id] : selected.filter((id) => id !== d.id))}/></td><td><strong>{d.original_filename}</strong></td><td>{d.document_type || "—"}</td><td>{d.upload_timestamp ? new Date(d.upload_timestamp).toLocaleString() : "—"}</td><td><StatusBadge value={d.processing_status}/></td><td><StatusBadge value={d.review_status}/></td><td className="tabular">{d.processing_duration == null ? "—" : `${Number(d.processing_duration).toFixed(2)} s`}</td><td><div className="row-actions"><button title="Open" aria-label={`Open ${d.original_filename}`} onClick={() => navigate(`/documents/${d.id}`)}><ExternalLink/></button><a title="Download" aria-label={`Download ${d.original_filename}`} href={api.downloadUrl(d.id)} target="_blank" rel="noreferrer"><Download/></a><button title="Reprocess" aria-label={`Reprocess ${d.original_filename}`} disabled={d.processing_status === "processing" || reprocessingId === d.id} onClick={() => reprocess(d.id)}><RefreshCw className={reprocessingId === d.id ? "is-spinning" : ""}/></button><button title="Delete" aria-label={`Delete ${d.original_filename}`} onClick={() => remove(d.id)}><Trash2/></button></div></td></tr>)}</tbody></table></div>}
  </>;
}
