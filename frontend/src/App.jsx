import { useEffect, useState } from "react";
import { createVerification, getCapabilities } from "./api/client";
import ResultPanel from "./components/ResultPanel";
import UploadForm from "./components/UploadForm";

export default function App() {
  const [job, setJob] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [capabilities, setCapabilities] = useState(null);

  useEffect(() => {
    getCapabilities().then(setCapabilities).catch(() => setCapabilities(null));
  }, []);

  const submit = async (input) => {
    setBusy(true);
    setError("");
    try {
      setJob(await createVerification(input));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <header>
        <a className="brand" href="/"><span>ಧ</span> Dhara Verify</a>
        <div className="prototype">Research prototype</div>
      </header>
      <main>
        <section className="hero">
          <div>
            <div className="eyebrow">Trust, with evidence</div>
            <h1>Land records deserve<br />a closer look.</h1>
          </div>
          <p>Compare uploaded records with a curated knowledge base, immutable hashes, and explainable risk signals.</p>
        </section>

        <section className="pipeline-flow">
          <div className="section-label">System Architecture</div>
          <h3>Multi-Agent AI & Blockchain Verification Pipeline</h3>
          <div className="pipeline-steps">
            <div className={`step ${busy ? "active" : job ? "done" : ""}`}>
              <div className="step-num">{job ? "✓" : "1"}</div>
              <div className="step-content">
                <strong>OCR Engine</strong>
                <span>PaddleOCR Kannada</span>
              </div>
            </div>
            <div className={`step ${busy ? "active" : job ? "done" : ""}`}>
              <div className="step-num">{job ? "✓" : "2"}</div>
              <div className="step-content">
                <strong>LayoutLMv3</strong>
                <span>NLP Field Alignment</span>
              </div>
            </div>
            <div className={`step ${busy ? "active" : job ? "done" : ""}`}>
              <div className="step-num">{job ? "✓" : "3"}</div>
              <div className="step-content">
                <strong>S-BERT + FAISS</strong>
                <span>Duplicate Owner Check</span>
              </div>
            </div>
            <div className={`step ${busy ? "active" : job ? "done" : ""}`}>
              <div className="step-num">{job ? "✓" : "4"}</div>
              <div className="step-content">
                <strong>Autoencoder</strong>
                <span>ML Anomaly Detector</span>
              </div>
            </div>
            <div className={`step ${busy ? "active" : job ? "done" : ""}`}>
              <div className="step-num">{job ? "✓" : "5"}</div>
              <div className="step-content">
                <strong>YOLOv8</strong>
                <span>Boundary Sketch Check</span>
              </div>
            </div>
            <div className={`step ${busy ? "active" : job ? "done" : ""}`}>
              <div className="step-num">{job ? "✓" : "6"}</div>
              <div className="step-content">
                <strong>Hyperledger</strong>
                <span>On-Chain Trust Anchor</span>
              </div>
            </div>
          </div>
        </section>
        {error && <div className="error-banner">{error}</div>}
        {capabilities && capabilities.ledger.backend === "local_ledger" && (
          <div className="runtime-banner">
            Development runtime: local ledger and transparent fallback engines are active.
          </div>
        )}
        <div className="workspace">
          <UploadForm busy={busy} onSubmit={submit} />
          <ResultPanel job={job} />
        </div>
      </main>
      <footer>Decision support only — not a substitute for official land records or legal due diligence.</footer>
    </>
  );
}
