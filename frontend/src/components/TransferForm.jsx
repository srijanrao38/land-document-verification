import { useState } from "react";
import { createTransfer } from "../api/client";

export default function TransferForm() {
  const [surveyNumber, setSurveyNumber] = useState("");
  const [sellerName, setSellerName] = useState("");
  const [buyerName, setBuyerName] = useState("");
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file || !surveyNumber || !sellerName || !buyerName) {
      setError("Please fill out all fields and select a file.");
      return;
    }
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const res = await createTransfer({
        surveyNumber,
        sellerName,
        buyerName,
        file,
      });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card transfer-card">
      <div className="card-header">
        <h2>Initiate Ownership Transfer</h2>
        <p className="card-desc">Submit a draft sale deed to verify ownership eligibility and check for anomalies.</p>
      </div>

      <form onSubmit={handleSubmit} className="form-layout">
        <div className="form-group">
          <label htmlFor="survey-num">Survey Number</label>
          <input
            id="survey-num"
            type="text"
            placeholder="e.g. SN-45"
            value={surveyNumber}
            onChange={(e) => setSurveyNumber(e.target.value)}
            disabled={busy}
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="seller">Seller Name (Current Owner)</label>
          <input
            id="seller"
            type="text"
            placeholder="e.g. Ravi Kumar"
            value={sellerName}
            onChange={(e) => setSellerName(e.target.value)}
            disabled={busy}
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="buyer">Buyer Name (Intended Owner)</label>
          <input
            id="buyer"
            type="text"
            placeholder="e.g. Priya Patel"
            value={buyerName}
            onChange={(e) => setBuyerName(e.target.value)}
            disabled={busy}
            required
          />
        </div>

        <div className="form-group">
          <label>Draft Sale Deed (PDF)</label>
          <div className="file-dropzone">
            <input
              type="file"
              accept=".pdf"
              id="deed-upload"
              onChange={(e) => setFile(e.target.files[0])}
              disabled={busy}
              required
            />
            <label htmlFor="deed-upload" className="file-label">
              {file ? (
                <span className="file-selected">{file.name}</span>
              ) : (
                <span>Click or drag sale deed PDF here</span>
              )}
            </label>
            <button
              type="button"
              className="mock-upload-btn"
              onClick={async () => {
                try {
                  const res = await fetch("/test_upload.pdf");
                  const blob = await res.blob();
                  const mockFile = new File([blob], "test_upload.pdf", { type: "application/pdf" });
                  setFile(mockFile);
                } catch (e) {
                  console.error(e);
                }
              }}
              style={{ fontSize: "11px", padding: "6px 12px", marginTop: "8px", border: "1px dashed #ccc", cursor: "pointer", background: "none" }}
            >
              Mock Upload test_upload.pdf
            </button>
          </div>
        </div>

        {error && <div className="error-banner">{error}</div>}

        <button type="submit" className="btn btn-primary" disabled={busy}>
          {busy ? (
            <span className="spinner-container">
              <span className="spinner"></span> Running AI Pipelines...
            </span>
          ) : (
            "Verify & Submit Request"
          )}
        </button>
      </form>

      {result && (
        <div className="transfer-result-panel">
          <h3>Verification Status</h3>
          <div className="status-indicator">
            <span className={`status-badge ${result.status || ""}`}>
              {(result.status || "").replace(/_/g, " ").toUpperCase()}
            </span>
          </div>

          <div className="metrics-summary">
            <div className="metric">
              <span className="metric-label">Seller Matching</span>
              <span className={`metric-value ${result.verification_result?.seller_matched ? "success" : "danger"}`}>
                {result.verification_result?.seller_matched ? "MATCHED" : "MISMATCH"}
              </span>
            </div>
            <div className="metric">
              <span className="metric-label">Deed Verification Score</span>
              <span className="metric-value font-mono">
                {result.verification_result?.verification_score}%
              </span>
            </div>
            <div className="metric">
              <span className="metric-label">Fraud Risk Score</span>
              <span className="metric-value font-mono">
                {result.verification_result?.fraud_score}%
              </span>
            </div>
          </div>

          {result.registrar_notes && (
            <div className="registrar-info-box">
              <strong>System Decision Notes:</strong>
              <p>{result.registrar_notes}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
