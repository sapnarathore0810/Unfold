import { useEffect, useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import { Download, ExternalLink } from "lucide-react";
import { api } from "../services/api";
import { ErrorState, LoadingState, StatusBadge } from "../components/Common";

const invoiceFields = [
  ["invoice_number","Invoice number"],["vendor_name","Vendor name"],["invoice_date","Invoice date"],["due_date","Due date"],
  ["currency","Currency"],["subtotal","Subtotal"],["tax_amount","Tax"],["gst_number","GST number"],["discount","Discount"],["total_amount","Total"],
];
const receiptFields = [["merchant_name","Merchant"],["receipt_number","Receipt number"],["transaction_date","Transaction date"],["currency","Currency"],["subtotal","Subtotal"],["tax_amount","Tax"],["total_amount","Total"]];

export default function Workspace() {
  const { id } = useParams();
  const [document, setDocument] = useState(null);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("fields");
  const [corrections, setCorrections] = useState({});
  const [feedback, setFeedback] = useState("");
  const load = () => api.document(id).then((d) => { setDocument(d); setCorrections(d.corrected_extraction || d.original_extraction || {}); }).catch((e) => setError(e.message));
  useEffect(() => { load(); }, [id]);
  const pages = document?.processing_result?.pages || [];
  const boxes = pages.flatMap((p) => p.bounding_boxes || []);
  const fields = useMemo(() => document?.document_type === "Invoice" ? invoiceFields : document?.document_type === "Receipt" ? receiptFields : null, [document]);
  const downloadExport = (format) => {
    const link = globalThis.document.createElement("a");
    link.href = api.exportUrl(id, format);
    link.download = "";
    link.click();
  };
  const save = async () => { setFeedback(""); try { const result = await api.review(id, corrections); setDocument(result); setFeedback("Corrections saved and validation refreshed."); } catch (e) { setFeedback(e.message); } };
  const approve = async () => { setFeedback(""); try { const result = await api.approve(id); setDocument(result); setFeedback("Document approved."); } catch (e) { setFeedback(e.message); } };
  if (error) return <ErrorState error={error}/>;
  if (!document) return <LoadingState label="Loading document workspace…" />;
  const mime = document.mime_type || "";
  const isPdf = mime.includes("pdf") || document.original_filename?.toLower?.().endsWith(".pdf");
  return (
    <div className="workspace">
      <div className="workspace-heading"><div><div className="eyebrow">Document {id}</div><h1>{document.original_filename}</h1></div><div className="workspace-actions"><a className="button" href={api.downloadUrl(id)} target="_blank" rel="noreferrer"><Download size={16}/>Download</a><div className="export-menu"><button className="button">Export</button><div><button onClick={() => downloadExport("json")}>JSON</button><button onClick={() => downloadExport("csv")}>CSV</button><button onClick={() => downloadExport("xlsx")}>Excel XLSX</button></div></div></div></div>
      <div className="workspace-grid">
        <section className="preview-panel">
          <div className="preview-toolbar"><span>Original document</span><a href={api.previewUrl(id)} target="_blank" rel="noreferrer" aria-label="Open preview"><ExternalLink size={17}/></a></div>
          {isPdf ? <iframe src={api.previewUrl(id)} title="PDF preview"/> : <img src={api.previewUrl(id)} alt="Original document preview"/>}
        </section>
        <section className="review-panel">
          <div className="document-meta"><div><span>Document type</span><strong>{document.document_type || "Unknown"}</strong></div><div><span>Processing</span><StatusBadge value={document.processing_status}/></div><div><span>Review</span><StatusBadge value={document.review_status}/></div></div>
          <div className="tabs"><button className={tab === "fields" ? "active" : ""} onClick={() => setTab("fields")}>Extracted fields</button><button className={tab === "text" ? "active" : ""} onClick={() => setTab("text")}>Extracted text</button><button className={tab === "processing" ? "active" : ""} onClick={() => setTab("processing")}>Processing</button></div>
          {tab === "fields" && <>
            {fields ? <div className="field-list">{fields.map(([key,label]) => {
              const warnings = document.processing_result?.normalization_warnings || [];
              const uncertain = warnings.some((warning) => (
                (key === "invoice_number" && /identifier/i.test(warning)) ||
                (key === "invoice_date" && /date/i.test(warning))
              ));
              const missing = corrections[key] == null || String(corrections[key]).trim() === "";
              return <label className={`${missing ? "missing-field" : ""} ${uncertain ? "uncertain-field" : ""}`} key={key}><span>{label}{missing ? " — Missing" : ""}{uncertain ? " — OCR normalization uncertain" : ""}</span><input value={corrections[key] ?? ""} onChange={(e) => setCorrections({ ...corrections, [key]: e.target.value })}/>{document.original_extraction?.[key] != null && <small>Original: {String(document.original_extraction[key])}</small>}</label>;
            })}</div> :
              <div className="field-list"><label><span>Extracted text</span><textarea value={document.processing_result?.combined_text || ""} readOnly/></label></div>}
            <ValidationPanel validation={document.validation}/>
            {feedback && <div className={feedback.includes("saved") || feedback.includes("approved") ? "success-panel" : "error-panel"}>{feedback}</div>}
            <div className="review-actions"><button className="button" onClick={save}>Save corrections</button><button className="button primary" onClick={approve} disabled={document.processing_status === "processing"}>Approve document</button></div>
          </>}
          {tab === "text" && <div className="text-view">{document.processing_result?.combined_text || document.original_text || "No extracted text."}</div>}
          {tab === "processing" && <div className="processing-view">
            <p><strong>Duration:</strong> {document.processing_duration == null ? "Unavailable" : `${Number(document.processing_duration).toFixed(2)} s`}</p>
            {(pages || []).map((page) => <div className="method-row" key={page.page_number}>
              <p><strong>Page {page.page_number} processing method:</strong> {page.processing_method === "ocr" ? "OCR" : "Direct text extraction"}</p>
              {page.processing_method === "ocr"
                ? <p><strong>OCR confidence:</strong> {page.ocr_confidence == null ? "Unavailable" : `${Number(page.ocr_confidence).toFixed(1)}%`}</p>
                : <p><strong>OCR confidence:</strong> Not applicable — Direct text extraction</p>}
            </div>)}
            <details><summary>OCR words and coordinates ({boxes.length})</summary>{boxes.length ? <table><thead><tr><th>Text</th><th>Left</th><th>Top</th><th>Width</th><th>Height</th><th>Confidence</th></tr></thead><tbody>{boxes.map((b,i)=><tr key={i}><td>{b.text}</td><td>{b.left}</td><td>{b.top}</td><td>{b.width}</td><td>{b.height}</td><td>{b.confidence}</td></tr>)}</tbody></table> : <p>No OCR words available.</p>}<p className="note">Coordinates use Tesseract image-page space. Bounding boxes are not drawn because page/image dimensions are unavailable for reliable mapping.</p></details></div>}
        </section>
      </div>
    </div>
  );
}

function ValidationPanel({ validation }) {
  const hasIssues = validation?.errors?.length || validation?.warnings?.length;
  return <div className={`validation ${hasIssues ? "" : "valid"}`}><h3>Validation</h3>{validation?.errors?.length ? <><strong>Errors</strong><ul>{validation.errors.map((x,i)=><li key={i}>{x}</li>)}</ul></> : null}{validation?.warnings?.length ? <><strong>Warnings</strong><ul>{validation.warnings.map((x,i)=><li key={i}>{x}</li>)}</ul></> : <p className="validation-success">Validation passed with no warnings or errors.</p>}</div>;
}
