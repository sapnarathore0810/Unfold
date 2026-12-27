import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, FileText, Trash2, UploadCloud } from "lucide-react";
import { api } from "../services/api";
import { PageHeader } from "../components/Common";

const allowed = [".pdf", ".jpg", ".jpeg", ".png"];
export default function UploadPage() {
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [dragActive, setDragActive] = useState(false);
  const [success, setSuccess] = useState("");
  const input = useRef();
  const navigate = useNavigate();
  const validate = (candidate) => {
    setError("");
    setSuccess("");
    if (!candidate) return;
    const suffix = candidate.name.toLowerCase().slice(candidate.name.lastIndexOf("."));
    if (!allowed.includes(suffix)) return setError("Choose a PDF, JPG, JPEG or PNG file.");
    if (candidate.size > 25 * 1024 * 1024) return setError("The file exceeds the 25 MB upload limit.");
    setFile(candidate);
  };
  const submit = async () => {
    if (!file || busy) return;
    setBusy(true); setError("");
    try {
      const result = await api.upload(file);
      setSuccess("Document processed successfully.");
      navigate(`/documents/${result.id}`);
    } catch (e) { setError(e.message); }
    finally { setBusy(false); }
  };
  return <>
    <PageHeader eyebrow="Documents" title="Upload documents" description="Send a document to the local Unfold processing pipeline." />
    <div className="upload-layout">
      <div className={`upload-zone ${file ? "selected" : ""} ${dragActive ? "drag-active" : ""}`} onDragEnter={(e)=>{e.preventDefault();setDragActive(true)}} onDragLeave={()=>setDragActive(false)} onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); setDragActive(false); validate(e.dataTransfer.files[0]); }}>
        <input ref={input} type="file" accept=".pdf,.jpg,.jpeg,.png" onChange={(e) => validate(e.target.files[0])} />
        <div className="upload-zone-icon"><UploadCloud size={28}/></div>
        <h2>{file ? file.name : "Drop a document here"}</h2>
        <p>{file ? `${(file.size / 1024 / 1024).toFixed(2)} MB` : "PDF, JPG, JPEG or PNG · 25 MB maximum"}</p>
        <button className="button upload-browse" type="button" onClick={() => input.current?.click()}>{file ? "Choose another" : "Browse files"}</button>
      </div>
      <aside className="panel upload-summary">
        <h2>Selected document</h2>
        {file ? <div className="selected-file"><FileText/><div><strong>{file.name}</strong><span>{(file.size / 1024).toFixed(0)} KB</span></div><button aria-label="Remove file" onClick={() => setFile(null)}><Trash2 size={17}/></button></div> : <p>No document selected.</p>}
        {error && <div className="error-panel">{error}</div>}
        {success && <div className="success-panel"><CheckCircle2 size={16}/> {success}</div>}
        <button className="button primary full" disabled={!file || busy} onClick={submit}>{busy ? <><span className="button-spinner"/>Processing…</> : "Process document"}</button>
      </aside>
    </div>
  </>;
}
