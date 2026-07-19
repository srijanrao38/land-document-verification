import { useEffect, useState } from "react";
import { createVerification, getCapabilities } from "./api/client";
import ResultPanel from "./components/ResultPanel";
import UploadForm from "./components/UploadForm";
import TransferForm from "./components/TransferForm";
import RegistrarPortal from "./components/RegistrarPortal";
import ProvenanceExplorer from "./components/ProvenanceExplorer";

export default function App() {
  const [activeTab, setActiveTab] = useState("verification");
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
        <a className="brand" href="/"><span>L</span> LandGuard AI</a>
        <nav className="nav-tabs">
          <button
            className={`nav-link ${activeTab === "verification" ? "active" : ""}`}
            onClick={() => setActiveTab("verification")}
          >
            Document Verification
          </button>
          <button
            className={`nav-link ${activeTab === "transfer" ? "active" : ""}`}
            onClick={() => setActiveTab("transfer")}
          >
            Transfer Ownership
          </button>
          <button
            className={`nav-link ${activeTab === "registrar" ? "active" : ""}`}
            onClick={() => setActiveTab("registrar")}
          >
            Registrar Portal
          </button>
          <button
            className={`nav-link ${activeTab === "provenance" ? "active" : ""}`}
            onClick={() => setActiveTab("provenance")}
          >
            Provenance Explorer
          </button>
        </nav>
      </header>

      <main>
        {activeTab === "verification" && (
          <>
            <section className="hero">
              <div>
                <div className="eyebrow">Government of Karnataka — Revenue Department</div>
                <h1>LandGuard AI<br />Verification Portal</h1>
              </div>
              <p>Securely verify land records, submit ownership transfer requests, authorize sale deeds, and explore blockchain-anchored title provenance histories.</p>
            </section>

            {error && <div className="error-banner">{error}</div>}
            <div className="workspace">
              <UploadForm busy={busy} onSubmit={submit} />
              <ResultPanel job={job} />
            </div>
          </>
        )}

        {activeTab === "transfer" && (
          <section className="tab-section">
            <div className="workspace-single">
              <TransferForm />
            </div>
          </section>
        )}

        {activeTab === "registrar" && (
          <section className="tab-section">
            <div className="workspace-single">
              <RegistrarPortal />
            </div>
          </section>
        )}

        {activeTab === "provenance" && (
          <section className="tab-section">
            <div className="workspace-single">
              <ProvenanceExplorer />
            </div>
          </section>
        )}
      </main>
      <footer>Decision support only - not a substitute for official land records or legal due diligence.</footer>
    </>
  );
}
