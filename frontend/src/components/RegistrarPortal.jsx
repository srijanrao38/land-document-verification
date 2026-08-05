import { useEffect, useState } from "react";
import { approveTransfer, listTransfers, rejectTransfer, transferReportUrl, downloadPdfReport, openPdfInNewTab } from "../api/client";

export default function RegistrarPortal() {
  const [transfers, setTransfers] = useState([]);
  const [selected, setSelected] = useState(null);
  const [notes, setNotes] = useState("");
  const [registrarId, setRegistrarId] = useState("REG-OFFICER-01");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const loadTransfers = async () => {
    try {
      const data = await listTransfers();
      setTransfers(data);
      if (selected) {
        const updated = data.find((t) => t.id === selected.id);
        if (updated) setSelected(updated);
      }
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    loadTransfers();
  }, []);

  const handleApprove = async () => {
    if (!selected) return;
    setBusy(true);
    setError("");
    try {
      await approveTransfer(selected.id, notes, registrarId);
      setNotes("");
      await loadTransfers();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleReject = async () => {
    if (!selected) return;
    setBusy(true);
    setError("");
    try {
      await rejectTransfer(selected.id, notes);
      setNotes("");
      await loadTransfers();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="registrar-dashboard">
      <div className="transfers-sidebar">
        <h3>Transfer Queue</h3>
        <p className="sidebar-desc">Queue of submitted land transfer requests.</p>
        <div className="transfers-list">
          {transfers.length === 0 ? (
            <div className="empty-state">No transfer requests found.</div>
          ) : (
            transfers.map((t) => (
              <div
                key={t.id}
                className={`transfer-item ${selected?.id === t.id ? "active" : ""}`}
                onClick={() => {
                  setSelected(t);
                  setNotes(t.registrar_notes || "");
                }}
              >
                <div className="item-header">
                  <strong>{t.survey_number}</strong>
                  <span className={`status-badge ${t.status}`}>
                    {t.status.replace(/_/g, " ").toUpperCase()}
                  </span>
                </div>
                <div className="item-detail">
                  {t.seller_name} &rarr; {t.buyer_name}
                </div>
                <div className="item-date">
                  {new Date(t.created_at).toLocaleDateString()}
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="transfer-viewer">
        {selected ? (
          <div className="viewer-content">
            <div className="viewer-header">
              <h2>Request Assessment</h2>
              <span className="request-id">ID: {selected.id}</span>
            </div>

            <div className="grid-details">
              <div className="detail-card">
                <h4>Proposed Transaction</h4>
                <p><strong>Survey Number:</strong> {selected.survey_number}</p>
                <p><strong>Seller Name:</strong> {selected.seller_name}</p>
                <p><strong>Buyer Name:</strong> {selected.buyer_name}</p>
              </div>

              <div className="detail-card">
                <h4>AI Extraction Results</h4>
                {selected.verification_result?.extracted_fields ? (
                  <>
                    <p><strong>Extracted Owner:</strong> {selected.verification_result.extracted_fields.owner_name || "N/A"}</p>
                    <p><strong>Extracted Survey:</strong> {selected.verification_result.extracted_fields.survey_number || "N/A"}</p>
                    <p><strong>Extracted Area:</strong> {selected.verification_result.extracted_fields.land_area || "N/A"}</p>
                  </>
                ) : (
                  <p className="placeholder-text">Pipeline did not run or failed.</p>
                )}
              </div>
            </div>

            {selected.verification_result && (
              <div className="verification-report-summary">
                <h3>AI Verification Verification</h3>
                <div className="metrics-bars">
                  <div className="bar-group">
                    <div className="bar-label">
                      <span>Owner Eligibility Check</span>
                      <strong className={selected.verification_result.seller_matched ? "text-success" : "text-danger"}>
                        {selected.verification_result.seller_matched ? "VERIFIED (Owner Valid)" : "REJECTED (Seller Name Mismatch)"}
                      </strong>
                    </div>
                    <div className="progress-bar-bg">
                      <div
                        className={`progress-bar ${selected.verification_result.seller_matched ? "success" : "danger"}`}
                        style={{ width: selected.verification_result.seller_matched ? "100%" : "0%" }}
                      ></div>
                    </div>
                  </div>

                  <div className="bar-group">
                    <div className="bar-label">
                      <span>Deed Verification Score</span>
                      <strong>{selected.verification_result.verification_score}%</strong>
                    </div>
                    <div className="progress-bar-bg">
                      <div
                        className="progress-bar"
                        style={{ width: `${selected.verification_result.verification_score}%` }}
                      ></div>
                    </div>
                  </div>

                  <div className="bar-group">
                    <div className="bar-label">
                      <span>Fraud Anomaly Risk</span>
                      <strong>{selected.verification_result.fraud_score}%</strong>
                    </div>
                    <div className="progress-bar-bg">
                      <div
                        className={`progress-bar ${selected.verification_result.fraud_score > 30 ? "danger" : "success"}`}
                        style={{ width: `${selected.verification_result.fraud_score}%` }}
                      ></div>
                    </div>
                  </div>
                </div>

                {selected.verification_result.fraud_anomalies?.length > 0 && (
                  <div className="anomalies-list">
                    <strong>Flagged Anomalies:</strong>
                    <ul>
                      {selected.verification_result.fraud_anomalies.map((a, idx) => (
                        <li key={idx} className="anomaly-text">{a}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}

            {error && <div className="error-banner">{error}</div>}

            <div className="actions-card">
              <h3>Registrar Decision Panel</h3>
              {selected.status === "pending_registrar_approval" ? (
                <div className="decision-form">
                  <div className="form-group">
                    <label>Registrar ID</label>
                    <input
                      type="text"
                      value={registrarId}
                      onChange={(e) => setRegistrarId(e.target.value)}
                      disabled={busy}
                    />
                  </div>
                  <div className="form-group">
                    <label>Notes / Decision Justification</label>
                    <textarea
                      placeholder="Enter justification for approval/rejection..."
                      value={notes}
                      onChange={(e) => setNotes(e.target.value)}
                      disabled={busy}
                    ></textarea>
                  </div>
                  <div className="btn-row">
                    <button
                      className="btn btn-success"
                      onClick={handleApprove}
                      disabled={busy}
                    >
                      Approve & Anchor Transaction
                    </button>
                    <button
                      className="btn btn-danger"
                      onClick={handleReject}
                      disabled={busy}
                    >
                      Reject Request
                    </button>
                  </div>
                </div>
              ) : (
                <div className="decision-completed">
                  <p>
                    This transaction has been resolved. Status:{" "}
                    <strong className={`resolved-status ${selected.status}`}>
                      {selected.status.toUpperCase()}
                    </strong>
                  </p>
                  {selected.registrar_notes && (
                    <blockquote className="notes-quote">
                      <strong>Notes:</strong> {selected.registrar_notes}
                    </blockquote>
                  )}
                  {selected.completed_at && (
                    <p className="timestamp">
                      Resolved on: {new Date(selected.completed_at).toLocaleString()}
                    </p>
                  )}
                  {(selected.status === "approved" || selected.status === "rejected") && (
                    <div className="pdf-actions-row" style={{ display: "flex", gap: "10px", marginTop: "12px" }}>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        style={{ flex: 1 }}
                        onClick={async () => {
                          try {
                            await openPdfInNewTab(transferReportUrl(selected.id));
                          } catch (err) {
                            alert(err.message);
                          }
                        }}
                      >
                        👁️ View PDF Online
                      </button>
                      <button
                        type="button"
                        className="btn btn-primary"
                        style={{ flex: 1 }}
                        onClick={async () => {
                          try {
                            const safeSurvey = String(selected.survey_number || "report").replace(/[\/\\:*?"<>|]/g, "_");
                            await downloadPdfReport(
                              transferReportUrl(selected.id),
                              `transfer-report-${safeSurvey}.pdf`
                            );
                          } catch (err) {
                            alert(err.message);
                          }
                        }}
                      >
                        📥 Download PDF
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="viewer-placeholder">
            <p>Select a transfer request from the queue to perform registrar assessment.</p>
          </div>
        )}
      </div>
    </div>
  );
}
