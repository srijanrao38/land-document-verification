import { reportUrl } from "../api/client";

const percentage = (value) => `${Math.round((value || 0) * 100)}%`;

export default function ResultPanel({ job }) {
  if (!job) {
    return (
      <section className="result-card empty-state">
        <div className="seal">DV</div>
        <h2>Results appear here</h2>
        <p>Each signal is shown separately, so a confidence score never hides why the system reached it.</p>
      </section>
    );
  }
  if (job.status === "failed") {
    return <section className="result-card"><div className="verdict danger">Processing failed</div><p>{job.error_message}</p></section>;
  }
  const result = job.result;
  const labels = { verified: "Verified", manual_review: "Manual review", not_verified: "Not verified", tampered: "Tampered", already_exists: "Already exists" };
  const tone = result.verdict === "verified" ? "good" : result.verdict === "already_exists" ? "good" : result.verdict === "tampered" ? "danger" : result.verdict === "manual_review" ? "warn" : "danger";
  const signals = [
    ["OCR", percentage(result.ocr?.confidence), result.ocr?.engine],
    ["Trusted match", percentage(result.knowledge_base?.similarity), result.knowledge_base?.matched ? "Record found" : "No record found"],
    ["Ledger", result.blockchain?.verified === true ? "Verified" : result.blockchain?.verified === false ? "Not found" : "Unavailable", result.blockchain?.backend],
    ["Fraud risk", result.fraud?.level || "Unknown", `${percentage(result.fraud?.score)} score`],
    ["Boundary", result.boundary?.status?.replaceAll("_", " "), result.boundary?.reason || "-"],
    ["Knowledge base", result.knowledge_base_training?.ready ? "Trained" : "Pending", result.knowledge_base_training?.document_count ? `${result.knowledge_base_training.document_count} records` : "No trusted records"],
  ];

  return (
    <section className="result-card">
      <div className={`verdict ${tone}`}>{labels[result.verdict]}</div>
      <div className="score-row">
        <div><span>Decision confidence</span><strong>{percentage(result.confidence)}</strong></div>
        <div className="score-track"><span style={{ width: percentage(result.confidence) }} /></div>
      </div>
      <div className="signals">
        {signals.map(([label, value, detail]) => (
          <div className="signal" key={label}>
            <span>{label}</span><strong>{value}</strong><small>{detail}</small>
          </div>
        ))}
      </div>
      {!!result.fraud?.signals?.length && (
        <div className="notice">
          <strong>Review signals</strong>
          {result.fraud.signals.map((item) => <span key={item.code || item}>{item.message || item}</span>)}
        </div>
      )}
      {!!result.decision?.reasons?.length && (
        <div className="decision-reasons">
          <strong>Decision basis</strong>
          {result.decision.reasons.map((reason) => <span key={reason}>{reason}</span>)}
        </div>
      )}
      <div className="extracted-summary">
        <strong>Extracted record</strong>
        <span>{result.extraction?.fields?.owner_name || "Owner not extracted"}</span>
        <small>Survey {result.extraction?.fields?.survey_number || "not extracted"} / {result.extraction?.fields?.village || "village not extracted"}</small>
      </div>
      <details>
        <summary>Runtime limitations</summary>
        <ul>{result.limitations.map((item) => <li key={item}>{item}</li>)}</ul>
      </details>
      <a className="report-link" href={reportUrl(job.id)}>Download verification report</a>
      <small className="integrity">Integrity seal: {job.integrity_seal?.slice(0, 16) || "pending"}...</small>
    </section>
  );
}
