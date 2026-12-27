import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight, BarChart3, Blocks, CheckCircle2, ClipboardCheck, Download,
  Eye, FileText, FileCheck2, Gauge, Image, Layers3, ScanText, ShieldCheck,
  Sparkles, Upload, Workflow,
} from "lucide-react";


const features = [
  [ScanText, "Intelligent OCR", "Extract text and word-level evidence from digital PDFs and scanned documents."],
  [Blocks, "Document classification", "Identify invoices, receipts and general documents with explainable rules."],
  [Image, "Image preprocessing", "Prepare images with bounded grayscale, denoise, contrast and threshold workflows."],
  [FileText, "Structured extraction", "Turn document content into reviewable typed fields and source evidence."],
  [Layers3, "Line-item extraction", "Reconstruct table rows and invoice items using document coordinates."],
  [ShieldCheck, "Financial validation", "Surface arithmetic inconsistencies and missing required financial fields."],
  [ClipboardCheck, "Human review", "Preserve original AI results while reviewers correct and approve documents."],
  [Download, "Data exports", "Download JSON, CSV or Excel outputs with corrected values when available."],
];

function Brand({ light = false }) {
  return (
    <Link className={`landing-brand ${light ? "light" : ""}`} to="/" aria-label="Unfold home">
      <span className="landing-brand-mark" aria-hidden="true"><i /><i /></span>
      <span>
        <strong>Unfold</strong>
        <small>Beyond paperwork.</small>
      </span>
    </Link>
  );
}

export default function Landing() {
  const [metrics, setMetrics] = useState(null);
  const [metricsState, setMetricsState] = useState("loading");
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    let active = true;
    const apiBase = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1").replace(/\/$/, "");
    fetch(`${apiBase}/evaluation/extended`)
      .then((response) => {
        if (!response.ok) throw new Error("Benchmark report unavailable");
        return response.json();
      })
      .then((report) => {
        if (!active) return;
        setMetrics(report);
        setMetricsState("ready");
      })
      .catch(() => {
        if (active) setMetricsState("unavailable");
      });
    return () => { active = false; };
  }, []);

  const scrollTo = (id) => {
    setMobileOpen(false);
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const aggregate = metrics?.aggregate_metrics || {};
  const classification = aggregate.classification || {};
  const field = aggregate.field_extraction || {};
  const processing = aggregate.processing || {};

  return (
    <div className="landing">
      <header className="landing-nav-wrap">
        <nav className="landing-nav" aria-label="Primary navigation">
          <Brand />
          <div className={`landing-nav-links ${mobileOpen ? "open" : ""}`}>
            <button onClick={() => scrollTo("features")}>Features</button>
            <button onClick={() => scrollTo("how-it-works")}>How it works</button>
            <button onClick={() => scrollTo("performance")}>Performance</button>
            <Link className="landing-nav-workspace" to="/workspace">Open workspace <ArrowRight size={16}/></Link>
          </div>
          <button className="landing-menu" onClick={() => setMobileOpen((open) => !open)} aria-expanded={mobileOpen} aria-label="Toggle navigation">
            <span/><span/>
          </button>
        </nav>
      </header>

      <main>
        <section className="landing-hero">
          <div className="landing-hero-copy">
            <div className="landing-kicker"><Sparkles size={15}/> Document intelligence, thoughtfully applied</div>
            <h1>From paperwork<br/>to <em>possibilities.</em></h1>
            <p>Transform complex documents into structured, actionable information with AI-powered document intelligence.</p>
            <div className="landing-actions">
              <Link className="landing-button primary" to="/workspace">Get started <ArrowRight size={17}/></Link>
              <button className="landing-button secondary" onClick={() => scrollTo("features")}>Explore features</button>
            </div>
          </div>
          <IllustrativeProductPreview />
        </section>

        <section className="landing-trust-strip" aria-label="Platform capabilities">
          <span><CheckCircle2/>PDF & image intake</span>
          <span><ScanText/>OCR + spatial evidence</span>
          <span><ShieldCheck/>Human review</span>
          <span><Download/>Structured exports</span>
        </section>

        <section className="landing-section" id="features">
          <div className="landing-section-heading">
            <div>
              <span className="landing-label">Platform capabilities</span>
              <h2>One workflow for every document.</h2>
            </div>
            <p>Purpose-built modules work together, while raw evidence and uncertainty stay visible to reviewers.</p>
          </div>
          <div className="landing-feature-grid">
            {features.map(([Icon,title,description]) => (
              <article className="landing-feature" key={title}>
                <div className="landing-feature-icon"><Icon/></div>
                <h3>{title}</h3>
                <p>{description}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="landing-section workflow-section" id="how-it-works">
          <div className="landing-section-heading">
            <div><span className="landing-label">How it works</span><h2>From intake to export.</h2></div>
          </div>
          <div className="landing-workflow">
            {[
              [Upload, "Upload", "Add a PDF or supported image."],
              [ScanText, "Process", "Extract text and detect structure."],
              [ClipboardCheck, "Review", "Validate fields and resolve uncertainty."],
              [Download, "Export", "Download structured data."],
            ].map(([Icon,title,text], index) => (
              <article key={title}>
                <div className="workflow-number">0{index + 1}</div>
                <div className="workflow-icon"><Icon/></div>
                <h3>{title}</h3><p>{text}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="landing-section showcase-section">
          <div className="landing-showcase-copy">
            <span className="landing-label">Product workspace</span>
            <h2>Evidence stays close to every result.</h2>
            <p>Inspect source documents alongside extracted fields, OCR coordinates, preprocessing alternatives and line items in one review workspace.</p>
            <Link className="text-link" to="/workspace">Open the workspace <ArrowRight size={16}/></Link>
          </div>
          <div className="landing-showcase-grid">
            <article><Eye/><h3>OCR inspector</h3><p>Word evidence and confidence in the OCR input coordinate system.</p></article>
            <article><Workflow/><h3>Preprocessing</h3><p>Compare source and processing alternatives without obscuring provenance.</p></article>
            <article><FileCheck2/><h3>Human review</h3><p>Keep original and corrected values distinct through validation and approval.</p></article>
            <article><BarChart3/><h3>Evaluation</h3><p>Separate synthetic benchmarks from operational analytics.</p></article>
          </div>
        </section>

        <section className="landing-performance" id="performance">
          <div className="landing-performance-inner">
            <div className="performance-heading">
              <span>Evaluation snapshot</span>
              <h2>Measure the system,<br/>not the marketing.</h2>
              <p>Latest actual benchmark values, clearly labelled as synthetic and not a production guarantee.</p>
            </div>
            {metricsState === "loading" && <div className="performance-loading">Loading benchmark…</div>}
            {metricsState === "unavailable" && <div className="performance-loading">Benchmark report unavailable. Run or generate the evaluation report to populate this section.</div>}
            {metricsState === "ready" && metrics && (
              <div className="performance-metrics">
                <Metric value={metrics.dataset_size ?? "—"} label="Benchmark documents"/>
                <Metric value={classification.accuracy == null ? "—" : `${(classification.accuracy * 100).toFixed(1)}%`} label="Classification accuracy"/>
                <Metric value={field.accuracy == null ? "—" : `${(field.accuracy * 100).toFixed(1)}%`} label="Field extraction accuracy"/>
                <Metric value={processing.mean_duration_seconds == null ? "—" : `${processing.mean_duration_seconds.toFixed(2)} s`} label="Mean processing duration"/>
              </div>
            )}
          </div>
        </section>

        <section className="landing-final-cta">
          <div>
            <span>Unfold workspace</span>
            <h2>Less paperwork.<br/><em>More possibilities.</em></h2>
          </div>
          <Link className="landing-button primary" to="/workspace">Launch Unfold <ArrowRight size={17}/></Link>
        </section>
      </main>

      <footer className="landing-footer">
        <Brand light />
        <p>Beyond paperwork.</p>
        <div>
          <button onClick={() => scrollTo("features")}>Features</button>
          <button onClick={() => scrollTo("how-it-works")}>How it works</button>
          <Link to="/workspace">Workspace</Link>
          <a href="https://github.com/sapnarathore0810" target="_blank" rel="noreferrer">GitHub</a>
        </div>
      </footer>
    </div>
  );
}

function Metric({ value, label }) {
  return <div className="performance-metric"><strong>{value}</strong><span>{label}</span></div>;
}

function IllustrativeProductPreview() {
  return (
    <div className="landing-preview" aria-label="Illustrative Unfold workspace preview">
      <div className="preview-window-bar"><i/><i/><i/><span>Illustrative extraction workspace</span></div>
      <div className="preview-document">
        <div className="preview-paper">
          <span className="preview-invoice">TAX INVOICE</span>
          <b>Fictional Office Supply Invoice</b>
          <div className="preview-lines"><i/><i/><i/></div>
          <div className="preview-table"><span/><span/><span/><span/><span/><span/></div>
        </div>
        <div className="preview-fields">
          <div className="preview-fields-title">Extracted fields <span>Illustrative</span></div>
          {["Invoice number","Vendor","Invoice date","Total"].map((label) => <div className="preview-field" key={label}><small>{label}</small><i/></div>)}
          <div className="preview-validation"><CheckCircle2/> Validation requires human review</div>
        </div>
      </div>
    </div>
  );
}
