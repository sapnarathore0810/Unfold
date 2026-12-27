import { useEffect, useState } from "react";
import { api } from "../services/api";
import { EmptyState, ErrorState, LoadingState, PageHeader } from "../components/Common";

export default function Evaluation() {
  const [report, setReport] = useState(undefined);
  const [error, setError] = useState("");
  useEffect(() => {
    api.extendedEvaluation().then(setReport).catch(() =>
      api.evaluation().then(setReport).catch((e) => {
        if (/No evaluation report/i.test(e.message)) setReport(null);
        else setError(e.message);
      })
    );
  }, []);
  if (error) return <><PageHeader title="Evaluation"/><ErrorState error={error}/></>;
  if (report === undefined) return <LoadingState />;
  if (report === null) return <><PageHeader eyebrow="Benchmark" title="Evaluation" description="Synthetic, labelled pipeline evaluation."/><EmptyState title="Evaluation has not been run" text="Generate the dataset and run backend/evaluate.py to create the local report." /></>;
  if (report.dataset === "extended-50") {
    const metrics = report.aggregate_metrics || {};
    const classification = metrics.classification || {};
    const field = metrics.field_extraction || {};
    const processing = metrics.processing || {};
    const ocr = metrics.ocr || {};
    return <>
      <PageHeader eyebrow="Extended benchmark" title="Evaluation" description="Synthetic 50-document benchmark. Results are not real-world production guarantees." />
      <div className="stats-grid">
        <div className="stat-card"><span>Documents</span><strong>{report.dataset_size ?? "—"}</strong></div>
        <div className="stat-card"><span>Classification accuracy</span><strong>{classification.accuracy == null ? "—" : `${(classification.accuracy * 100).toFixed(1)}%`}</strong></div>
        <div className="stat-card"><span>Macro F1</span><strong>{classification.macro_f1 == null ? "—" : classification.macro_f1.toFixed(3)}</strong></div>
        <div className="stat-card"><span>Field extraction accuracy</span><strong>{field.accuracy == null ? "—" : `${(field.accuracy * 100).toFixed(1)}%`}</strong></div>
      </div>
      <div className="analytics-grid">
        <section className="panel"><h2>Dataset composition</h2><dl className="metrics">{Object.entries(report.dataset_composition || {}).map(([key,value])=><div key={key}><dt>{key.replaceAll("_"," ")}</dt><dd>{value}</dd></div>)}</dl></section>
        <section className="panel"><h2>Processing</h2><dl className="metrics"><div><dt>Success / failure</dt><dd>{processing.success_count ?? 0} / {processing.failure_count ?? 0}</dd></div><div><dt>Mean duration</dt><dd>{processing.mean_duration_seconds == null ? "—" : `${processing.mean_duration_seconds.toFixed(2)} s`}</dd></div><div><dt>Median duration</dt><dd>{processing.median_duration_seconds == null ? "—" : `${processing.median_duration_seconds.toFixed(2)} s`}</dd></div><div><dt>P95 duration</dt><dd>{processing.p95_duration_seconds == null ? "—" : `${processing.p95_duration_seconds.toFixed(2)} s`}</dd></div><div><dt>Mean OCR confidence</dt><dd>{ocr.mean_confidence == null ? "—" : `${ocr.mean_confidence.toFixed(1)}%`}</dd></div></dl></section>
        <section className="panel"><h2>Line items</h2><dl className="metrics">{Object.entries(metrics.line_items || {}).map(([key,value])=><div key={key}><dt>{key.replaceAll("_"," ")}</dt><dd>{value}</dd></div>)}</dl></section>
        <section className="panel"><h2>Financial validation</h2><dl className="metrics"><div><dt>Precision</dt><dd>{metrics.financial_validation?.precision == null ? "—" : metrics.financial_validation.precision.toFixed(3)}</dd></div><div><dt>Recall</dt><dd>{metrics.financial_validation?.recall == null ? "—" : metrics.financial_validation.recall.toFixed(3)}</dd></div><div><dt>F1</dt><dd>{metrics.financial_validation?.f1 == null ? "—" : metrics.financial_validation.f1.toFixed(3)}</dd></div><div><dt>TP / FP / TN / FN</dt><dd>{["tp","fp","tn","fn"].map(k=>metrics.financial_validation?.confusion?.[k] ?? 0).join(" / ")}</dd></div></dl></section>
        <section className="panel wide"><h2>OCR quality by condition</h2><div className="table-wrap"><table><thead><tr><th>Condition</th><th>Documents</th><th>CER</th><th>WER</th></tr></thead><tbody>{Object.entries(ocr.by_condition || {}).map(([name,value])=><tr key={name}><td>{name}</td><td>{value.documents}</td><td>{value.mean_cer == null ? "—" : value.mean_cer.toFixed(4)}</td><td>{value.mean_wer == null ? "—" : value.mean_wer.toFixed(4)}</td></tr>)}</tbody></table></div></section>
        <section className="panel wide"><h2>Preprocessing benchmark subset</h2>{(report.preprocessing_benchmark || []).length ? <div className="table-wrap"><table><thead><tr><th>Document</th><th>Method</th><th>CER</th><th>WER</th><th>Confidence</th><th>Duration</th></tr></thead><tbody>{report.preprocessing_benchmark.slice(0, 60).map((row,i)=><tr key={i}><td>{row.document}</td><td>{row.method}</td><td>{row.cer == null ? "—" : row.cer.toFixed(4)}</td><td>{row.wer == null ? "—" : row.wer.toFixed(4)}</td><td>{row.ocr_confidence == null ? "—" : row.ocr_confidence.toFixed(1)}</td><td>{row.duration_seconds == null ? "—" : `${row.duration_seconds.toFixed(2)} s`}</td></tr>)}</tbody></table></div> : <EmptyState title="No preprocessing benchmark" text="No controlled preprocessing rows are present in the saved report." />}</section>
        <section className="panel wide"><h2>Failures</h2>{(report.failures || []).length ? <div className="table-wrap"><table><thead><tr><th>Document</th><th>Condition</th><th>Error</th></tr></thead><tbody>{report.failures.map((failure,i)=><tr key={i}><td>{failure.document}</td><td>{failure.condition}</td><td>{failure.error}</td></tr>)}</tbody></table></div> : <EmptyState title="No failed documents" text="The report contains no recorded pipeline failures." />}</section>
      </div>
    </>;
  }
  const metrics = report.aggregate_metrics || {};
  const classification = metrics.classification || {};
  const matrix = classification.confusion_matrix || {};
  return <>
    <PageHeader eyebrow="Benchmark" title="Evaluation" description="Results from the synthetic labelled dataset. Not a universal real-world performance guarantee." />
    <div className="stats-grid">
      <div className="stat-card"><span>Evaluated documents</span><strong>{report.dataset_size ?? "—"}</strong></div>
      <div className="stat-card"><span>Classification accuracy</span><strong>{classification.accuracy == null ? "—" : `${(classification.accuracy * 100).toFixed(1)}%`}</strong></div>
      <div className="stat-card"><span>Macro F1</span><strong>{classification.macro_f1 == null ? "—" : classification.macro_f1.toFixed(3)}</strong></div>
      <div className="stat-card"><span>Review rate</span><strong>{metrics.review_rate == null ? "—" : `${(metrics.review_rate * 100).toFixed(1)}%`}</strong></div>
      <div className="stat-card"><span>Field extraction accuracy</span><strong>{metrics.field_extraction_accuracy == null ? "—" : `${(metrics.field_extraction_accuracy * 100).toFixed(1)}%`}</strong></div>
    </div>
    <div className="analytics-grid">
      <section className="panel"><h2>Text metrics</h2><dl className="metrics"><div><dt>OCR CER</dt><dd>{metrics.ocr_cer == null ? "Unavailable" : metrics.ocr_cer.toFixed(4)}</dd></div><div><dt>OCR WER</dt><dd>{metrics.ocr_wer == null ? "Unavailable" : metrics.ocr_wer.toFixed(4)}</dd></div><div><dt>Direct text CER</dt><dd>{metrics.direct_text_cer == null ? "Unavailable" : metrics.direct_text_cer.toFixed(4)}</dd></div><div><dt>Direct text WER</dt><dd>{metrics.direct_text_wer == null ? "Unavailable" : metrics.direct_text_wer.toFixed(4)}</dd></div></dl><p className="note">Lower CER and WER are better. OCR confidence is not measured accuracy.</p></section>
      <section className="panel"><h2>Processing</h2><dl className="metrics"><div><dt>Mean duration</dt><dd>{metrics.mean_processing_duration_seconds == null ? "—" : `${metrics.mean_processing_duration_seconds.toFixed(2)} s`}</dd></div><div><dt>Mean OCR confidence</dt><dd>{metrics.mean_ocr_confidence == null ? "—" : `${metrics.mean_ocr_confidence.toFixed(1)}%`}</dd></div><div><dt>Success / failure</dt><dd>{metrics.success_count ?? 0} / {metrics.failure_count ?? 0}</dd></div></dl></section>
      <section className="panel wide"><h2>Confusion matrix</h2><div className="table-wrap"><table><thead><tr><th>Actual \\ predicted</th>{["Invoice","Receipt","General document","Failed"].map((x)=><th key={x}>{x}</th>)}</tr></thead><tbody>{Object.keys(matrix).map((actual)=><tr key={actual}><th>{actual}</th>{["Invoice","Receipt","General document","__failed__"].map((pred)=><td key={pred}>{matrix[actual]?.[pred] ?? 0}</td>)}</tr>)}</tbody></table></div></section>
      <section className="panel wide"><h2>Preprocessing benchmark</h2>{(report.preprocessing_benchmark || []).length ? <div className="table-wrap"><table><thead><tr><th>Document</th><th>Method</th><th>CER</th><th>WER</th><th>Confidence</th><th>Duration</th></tr></thead><tbody>{report.preprocessing_benchmark.map((r,i)=><tr key={i}><td>{r.document}</td><td>{r.method}</td><td>{r.cer == null ? "—" : r.cer.toFixed(4)}</td><td>{r.wer == null ? "—" : r.wer.toFixed(4)}</td><td>{r.ocr_confidence == null ? "—" : r.ocr_confidence.toFixed(1)}</td><td>{r.duration_seconds == null ? "—" : `${r.duration_seconds.toFixed(2)} s`}</td></tr>)}</tbody></table></div> : <EmptyState title="No preprocessing benchmark" text="The benchmark will appear after execution." />}</section>
    </div>
  </>;
}
