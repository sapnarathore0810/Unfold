import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Upload } from "lucide-react";
import { BarChart, Bar, ResponsiveContainer, XAxis, YAxis, Tooltip } from "recharts";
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
    ["Total documents", data.total_documents],
    ["Processed", status.processed || 0],
    ["Needs review", status.needs_review || 0],
    ["Approved", data.review_status_counts?.approved || 0],
  ];
  return (
    <>
      <PageHeader eyebrow="Workspace" title="Overview" description="A live summary of document processing activity."
        actions={<Link className="button primary" to="/upload"><Upload size={17}/>Upload document</Link>} />
      {data.total_documents === 0 ? <EmptyState title="No documents yet" text="Upload a PDF or image to begin processing." action={<Link className="button" to="/upload">Upload document</Link>} /> :
        <>
          <div className="stats-grid">{cards.map(([label, value]) => <div className="stat-card" key={label}><span>{label}</span><strong>{value}</strong></div>)}</div>
          <div className="overview-grid">
            <section className="panel"><div className="panel-heading"><div><span>Document types</span><h2>Source distribution</h2></div></div>
              {types.length ? <div className="chart"><ResponsiveContainer><BarChart data={types}><XAxis dataKey="name"/><YAxis allowDecimals={false}/><Tooltip/><Bar dataKey="count" fill="#7EA88D" radius={[4,4,0,0]}/></BarChart></ResponsiveContainer></div> : <EmptyState title="No type data" text="Processed document categories will appear here." />}
            </section>
            <section className="panel"><div className="panel-heading"><div><span>Quality signals</span><h2>Processing metrics</h2></div></div>
              <dl className="metrics">
                <div><dt>Average duration</dt><dd>{data.average_processing_duration == null ? "Unavailable" : `${Number(data.average_processing_duration).toFixed(2)} s`}</dd></div>
                <div><dt>Average OCR confidence</dt><dd>{data.average_ocr_confidence == null ? "Unavailable" : `${Number(data.average_ocr_confidence).toFixed(1)}%`}</dd></div>
              </dl>
            </section>
          </div>
        </>
      }
    </>
  );
}
