import { useEffect, useState } from "react";
import { BarChart, Bar, CartesianGrid, Legend, Line, LineChart, PieChart, Pie, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../services/api";
import { EmptyState, ErrorState, LoadingState, PageHeader } from "../components/Common";

const colors = ["#182B24", "#7EA88D", "#C3A56B", "#8C9891"];

export default function Analytics() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api.analytics().then(setData).catch((e) => setError(e.message)); }, []);
  if (error) return <><PageHeader title="Analytics"/><ErrorState error={error}/></>;
  if (!data) return <LoadingState />;
  const toChart = (object) => Object.entries(object || {}).map(([name, value]) => ({ name, value }));
  const trends = (data.processing_trends || []).slice().reverse().map((x) => ({ date: x.date, documents: x.count }));
  const types = toChart(data.document_type_counts);
  const statuses = toChart(data.processing_status_counts);
  const review = toChart(data.review_status_counts);
  const methods = toChart(data.processing_method_distribution);
  return <>
    <PageHeader eyebrow="Measurement" title="Analytics" description="Database-backed processing activity. OCR confidence is not extraction accuracy."/>
    {data.total_documents === 0 ? <EmptyState title="No analytics yet" text="Processing data will appear after documents are uploaded."/> :
      <>
        <div className="stats-grid"><div className="stat-card"><span>Average duration</span><strong>{data.average_processing_duration == null ? "—" : `${Number(data.average_processing_duration).toFixed(2)} s`}</strong></div><div className="stat-card"><span>Average OCR confidence</span><strong>{data.average_ocr_confidence == null ? "—" : `${Number(data.average_ocr_confidence).toFixed(1)}%`}</strong></div><div className="stat-card"><span>Validation warnings</span><strong>{data.validation_warning_count || 0}</strong></div></div>
        <div className="analytics-grid">
          <section className="panel wide"><h2>Processing trends</h2>{trends.length ? <div className="chart tall"><ResponsiveContainer><LineChart data={trends}><CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="date"/><YAxis allowDecimals={false}/><Tooltip/><Line type="monotone" dataKey="documents" stroke="#182B24" strokeWidth={2}/></LineChart></ResponsiveContainer></div> : <EmptyState title="No trend data" text="Upload activity will appear here."/>}</section>
          <section className="panel"><h2>Document types</h2><ChartPie data={types}/></section>
          <section className="panel"><h2>Processing status</h2><ChartPie data={statuses}/></section>
          <section className="panel"><h2>Review status</h2><ChartPie data={review}/></section>
          <section className="panel"><h2>OCR vs direct text</h2>{methods.length ? <div className="chart"><ResponsiveContainer><BarChart data={methods}><XAxis dataKey="name"/><YAxis allowDecimals={false}/><Tooltip/><Bar dataKey="value" fill="#7EA88D"/></BarChart></ResponsiveContainer></div> : <EmptyState title="No method data" text="Processing methods will appear here."/>}</section>
          <section className="panel wide"><h2>Recent activity</h2><div className="activity-list">{(data.recent_document_activity || []).map((item) => <div key={item.id}><strong>{item.filename}</strong><span>{item.document_type || "Unknown"} · {item.processing_status} · {item.review_status}</span></div>)}</div></section>
        </div>
      </>}
  </>;
}

function ChartPie({ data }) {
  if (!data.length) return <EmptyState title="No data" text="Nothing to chart." />;
  return <div className="chart"><ResponsiveContainer><PieChart><Pie data={data} dataKey="value" nameKey="name" innerRadius={45} outerRadius={75}>{data.map((_, i) => <Cell key={i} fill={colors[i % colors.length]}/>)}</Pie><Tooltip/><Legend/></PieChart></ResponsiveContainer></div>;
}
