import { useEffect, useState } from "react";
import { BarChart, Bar, CartesianGrid, Legend, Line, LineChart, PieChart, Pie, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../services/api";
import { EmptyState, ErrorState, LoadingState, PageHeader } from "../components/Common";

const colors = ["#142B24", "#80A88F", "#C49A50", "#6F7E76", "#A8B9AF"];

const labels = {
  needs_review: "Needs review",
  not_reviewed: "Not reviewed",
  processed: "Processed",
  approved: "Approved",
  failed: "Failed",
  direct_text: "Direct text",
  ocr: "OCR",
};

function humanLabel(value) {
  return labels[value] || String(value).replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export default function Analytics() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api.analytics().then(setData).catch((e) => setError(e.message)); }, []);
  if (error) return <><PageHeader title="Analytics"/><ErrorState error={error}/></>;
  if (!data) return <LoadingState />;
  const toChart = (object) => Object.entries(object || {}).map(([name, value]) => ({ name: humanLabel(name), rawName:name, value }));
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
          <section className="panel wide"><h2>Processing trends</h2>{trends.length ? <div className="chart tall"><ResponsiveContainer><LineChart data={trends} margin={{top:12,right:18,bottom:5,left:-18}}><CartesianGrid stroke="#E7E8E2" strokeDasharray="3 3"/><XAxis dataKey="date" tick={{fill:"#66736d",fontSize:12}}/><YAxis allowDecimals={false} tick={{fill:"#66736d",fontSize:12}}/><Tooltip/><Line type="monotone" dataKey="documents" stroke="#142B24" strokeWidth={2.5} dot={{r:3,fill:"#80A88F"}}/></LineChart></ResponsiveContainer></div> : <EmptyState title="No trend data" text="Upload activity will appear here."/>}</section>
          <section className="panel"><h2>Document types</h2><ChartPie data={types}/></section>
          <section className="panel"><h2>Processing status</h2><ChartPie data={statuses}/></section>
          <section className="panel"><h2>Review status</h2><ChartPie data={review}/></section>
          <section className="panel"><h2>OCR vs direct text</h2>{methods.length ? <div className="chart"><ResponsiveContainer><BarChart data={methods} margin={{top:10,right:10,left:-22,bottom:5}}><XAxis dataKey="name" tick={{fill:"#66736d",fontSize:12}}/><YAxis allowDecimals={false} tick={{fill:"#66736d",fontSize:12}}/><Tooltip/><Bar dataKey="value" fill="#80A88F" radius={[5,5,0,0]}/></BarChart></ResponsiveContainer></div> : <EmptyState title="No method data" text="Processing methods will appear here."/>}</section>
          <section className="panel wide"><h2>Recent activity</h2><div className="activity-list">{(data.recent_document_activity || []).map((item) => <div key={item.id}><strong>{item.filename}</strong><span>{item.document_type || "Unknown"} · {item.processing_status} · {item.review_status}</span></div>)}</div></section>
        </div>
      </>}
  </>;
}

function ChartPie({ data }) {
  if (!data.length) return <EmptyState title="No data" text="Nothing to chart." />;
  const total = data.reduce((sum,item) => sum + item.value,0);
  return <div className="chart donut-chart"><ResponsiveContainer><PieChart><Pie data={data} dataKey="value" nameKey="name" innerRadius={52} outerRadius={78} paddingAngle={2}>{data.map((_, i) => <Cell key={i} fill={colors[i % colors.length]}/>)}</Pie><Tooltip/><Legend iconType="circle" wrapperStyle={{fontSize:12}}/><text x="50%" y="47%" textAnchor="middle" dominantBaseline="middle" className="donut-total">{total}</text><text x="50%" y="57%" textAnchor="middle" dominantBaseline="middle" className="donut-caption">total</text></PieChart></ResponsiveContainer></div>;
}
