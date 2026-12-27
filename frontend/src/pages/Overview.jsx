import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, CheckCircle2, Clock3, Files, ShieldCheck, Upload } from "lucide-react";
import { api } from "../services/api";
import { EmptyState, ErrorState, LoadingState, PageHeader, StatusBadge } from "../components/Common";

export default function Overview() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api.dashboard().then(setData).catch((e) => setError(e.message)); }, []);
  if (error) return <><PageHeader title="Overview" /><ErrorState error={error} /></>;
  if (!data) return <LoadingState />;
  const status = data.processing_status_counts || {};
  const types = Object.entries(data.document_type_counts || {}).map(([name, count]) => ({ name, count }));
  const cards = [
    ["Total documents", data.total_documents, Files],
    ["Processed", status.processed || 0, CheckCircle2],
    ["Needs review", status.needs_review || 0, Clock3],
    ["Approved", data.review_status_counts?.approved || 0, ShieldCheck],
    ["Failed", status.failed || 0, AlertCircle],
  ];
  return (
    <>
      <PageHeader eyebrow="Workspace" title="Overview" description="A live summary of document processing activity."
        actions={<Link className="button primary" to="/upload"><Upload size={17}/>Upload document</Link>} />
      {data.total_documents === 0 ? <EmptyState title="No documents yet" text="Upload a PDF or image to begin processing." action={<Link className="button" to="/upload">Upload document</Link>} /> :
        <>
          <div className="stats-grid">{cards.map(([label, value, Icon]) => <div className="stat-card kpi-card" key={label}><div className="kpi-icon"><Icon size={19}/></div><div><span>{label}</span><strong className="tabular">{value}</strong></div></div>)}</div>
          <div className="overview-grid">
            <section className="panel"><div className="panel-heading"><div><span>Document types</span><h2>Category breakdown</h2></div></div>
              {types.length ? <div className="type-breakdown">{types.map((type) => <div className="type-row" key={type.name}><div><span>{type.name}</span><strong className="tabular">{type.count}</strong></div><div className="type-track"><span style={{width:`${data.total_documents ? type.count/data.total_documents*100 : 0}%`}}/></div></div>)}</div> : <EmptyState title="No type data" text="Processed document categories will appear here." />}
            </section>
            <section className="panel compact-panel"><div className="panel-heading"><div><span>Processing</span><h2>Average metrics</h2></div></div>
              <dl className="metrics">
                <div><dt>Duration</dt><dd className="tabular">{data.average_processing_duration == null ? "Unavailable" : `${Number(data.average_processing_duration).toFixed(2)} s`}</dd></div>
                <div><dt>OCR confidence</dt><dd className="tabular">{data.average_ocr_confidence == null ? "Unavailable" : `${Number(data.average_ocr_confidence).toFixed(1)}%`}</dd></div>
              </dl>
            </section>
          </div>
          <RecentDocuments />
        </>
      }
    </>
  );
}

function RecentDocuments() {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    api.documents({page:1,page_size:5})
      .then((data) => setDocuments(data.items || []))
      .catch(() => setDocuments([]))
      .finally(() => setLoading(false));
  }, []);
  if (loading) return null;
  if (!documents.length) return null;
  return <section className="panel recent-panel"><div className="panel-heading recent-heading"><div><span>Activity</span><h2>Recent documents</h2></div><Link className="panel-link" to="/history">View history</Link></div><div className="table-wrap recent-table"><table><thead><tr><th>Document</th><th>Type</th><th>Processing</th><th>Review</th></tr></thead><tbody>{documents.map((document)=><tr key={document.id}><td><Link to={`/documents/${document.id}`}>{document.original_filename}</Link></td><td>{document.document_type || "—"}</td><td><StatusBadge value={document.processing_status}/></td><td><StatusBadge value={document.review_status}/></td></tr>)}</tbody></table></div></section>;
}
