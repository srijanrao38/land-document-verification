import { useState } from "react";
import { getProvenance } from "../api/client";

export default function ProvenanceExplorer() {
  const [query, setQuery] = useState("");
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setBusy(true);
    setError("");
    setData(null);
    try {
      const res = await getProvenance(query.trim());
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card provenance-explorer">
      <div className="card-header">
        <h2>Chain of Title Provenance Explorer</h2>
        <p className="card-desc">Trace the immutable blockchain ownership history of any land parcel by its Survey Number.</p>
      </div>

      <form onSubmit={handleSearch} className="search-bar-form">
        <input
          type="text"
          placeholder="Enter Survey Number (e.g. SN-45)..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          disabled={busy}
          required
        />
        <button type="submit" className="btn btn-primary" disabled={busy}>
          {busy ? "Searching..." : "Trace Title"}
        </button>
      </form>

      {error && <div className="error-banner">{error}</div>}

      {data && (
        <div className="provenance-results animate-fade-in">
          <div className="provenance-summary-header">
            <div className="summary-stat">
              <span className="stat-label">Current Owner</span>
              <strong className="stat-value text-accent">{data.current_owner}</strong>
            </div>
            <div className="summary-stat">
              <span className="stat-label">Total Transfers</span>
              <strong className="stat-value">{data.total_transfers}</strong>
            </div>
            <div className="summary-stat">
              <span className="stat-label">Land Area</span>
              <strong className="stat-value">{data.parcel_details?.land_area || "N/A"}</strong>
            </div>
            <div className="summary-stat">
              <span className="stat-label">Location Details</span>
              <strong className="stat-value">
                {data.parcel_details?.village}
                {data.parcel_details?.district ? `, ${data.parcel_details.district}` : ""}
              </strong>
            </div>
          </div>

          <div className="provenance-timeline">
            <h3>Chronological Title Chain</h3>
            <div className="timeline-container">
              {data.history && data.history.length > 0 ? (
                data.history.map((block, idx) => (
                  <div key={idx} className="timeline-node">
                    <div className="node-marker-container">
                      <div className={`node-marker ${block.type}`}>
                        {idx + 1}
                      </div>
                      {idx < data.history.length - 1 && <div className="node-connector"></div>}
                    </div>

                    <div className="node-card">
                      <div className="node-header">
                        <span className="node-type-label">
                          {block.type === "genesis" ? "GENESIS BLOCK" : "TRANSACTION BLOCK"}
                        </span>
                        <span className="node-time">
                          {new Date(block.timestamp).toLocaleString()}
                        </span>
                      </div>

                      <div className="node-body">
                        <div className="transfer-flow">
                          {block.type === "genesis" ? (
                            <p>
                              Original Baseline Owner: <strong>{block.owner_name}</strong>
                            </p>
                          ) : (
                            <p>
                              Seller: <strong>{block.seller_name}</strong> &rarr; Buyer: <strong>{block.buyer_name}</strong>
                            </p>
                          )}
                        </div>

                        <div className="node-meta-grid">
                          <div className="meta-item">
                            <span>Verification Score</span>
                            <strong>{block.verification_score}%</strong>
                          </div>
                          <div className="meta-item">
                            <span>Fraud Risk</span>
                            <strong className={block.fraud_score > 30 ? "text-danger" : ""}>
                              {block.fraud_score}%
                            </strong>
                          </div>
                          <div className="meta-item">
                            <span>Registrar Approval</span>
                            <span className={`status-badge-inline ${block.registrar_approval_status}`}>
                              {block.registrar_approval_status.toUpperCase()}
                            </span>
                          </div>
                          <div className="meta-item">
                            <span>Registrar Ref</span>
                            <strong>{block.registrar_id}</strong>
                          </div>
                        </div>

                        <div className="blockchain-hash-box">
                          <span className="hash-label">Blockchain Hash:</span>
                          <code className="hash-value" title={block.blockchain_hash}>
                            {block.blockchain_hash}
                          </code>
                        </div>
                      </div>
                    </div>
                  </div>
                ))
              ) : (
                <div className="empty-state">No blockchain records found for this survey number.</div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
