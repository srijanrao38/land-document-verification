import { useEffect, useState } from "react";
import { createVerification, getCapabilities } from "./api/client";
import { useAuth } from "./context/AuthContext";
import ResultPanel from "./components/ResultPanel";
import UploadForm from "./components/UploadForm";
import TransferForm from "./components/TransferForm";
import RegistrarPortal from "./components/RegistrarPortal";
import ProvenanceExplorer from "./components/ProvenanceExplorer";
import LoginModal from "./components/LoginModal";
import AuthPage from "./components/AuthPage";

export default function App() {
  const { user, activeSection, setActiveSection, logout } = useAuth();
  const [activeTab, setActiveTab] = useState("verification");
  const [job, setJob] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [capabilities, setCapabilities] = useState(null);
  const [isAuthModalOpen, setIsAuthModalOpen] = useState(false);

  useEffect(() => {
    getCapabilities().then(setCapabilities).catch(() => setCapabilities(null));
  }, []);

  // When active section changes, set default allowed tab
  useEffect(() => {
    if (activeSection === "sub_registrar") {
      if (activeTab !== "registrar" && activeTab !== "provenance") {
        setActiveTab("registrar");
      }
    } else {
      if (activeTab === "registrar") {
        setActiveTab("verification");
      }
    }
  }, [activeSection]);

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

  const displayName = user ? (user.full_name || user.username) : "";
  const displayId = user ? (user.official_id || user.username) : "";

  return (
    <>
      {/* Top Header */}
      <header>
        <div className="brand-group">
          <a className="brand" href="/"><span>L</span> LandGuard AI</a>
          <div className="section-badge-wrapper">
            {activeSection === "sub_registrar" ? (
              <span className="portal-badge badge-registrar">🏛️ Sub-Registrar Govt Portal</span>
            ) : (
              <span className="portal-badge badge-lawyer">⚖️ Lawyer & Client Portal</span>
            )}
          </div>
        </div>

        {/* Section Tabs */}
        <nav className="nav-tabs">
          {activeSection === "lawyer" ? (
            <>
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
                className={`nav-link ${activeTab === "provenance" ? "active" : ""}`}
                onClick={() => setActiveTab("provenance")}
              >
                Provenance Explorer
              </button>
            </>
          ) : (
            <>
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
            </>
          )}
        </nav>

        {/* User Auth Control */}
        <div className="auth-header-action">
          {user ? (
            <div className="user-profile-header-chip">
              <span className="user-icon">👤</span>
              <div className="user-info-text">
                <span className="user-name">{displayName}</span>
                <span className="user-id-badge">{displayId}</span>
              </div>
              <button className="btn-header-action" onClick={() => setIsAuthModalOpen(true)}>Switch</button>
              <button className="btn-header-logout" onClick={logout} title="Sign Out">Exit</button>
            </div>
          ) : (
            <button className="btn-switch-auth primary-login-btn" onClick={() => setIsAuthModalOpen(true)}>
              <span className="user-icon">🔑</span>
              <span>Sign In / Register</span>
            </button>
          )}
        </div>
      </header>

      {/* Top Section Switcher Banner */}
      <div className="section-switcher-bar">
        <div className="switcher-container">
          <span className="switcher-label">Active Portal Section:</span>
          <div className="switcher-toggle-group">
            <button
              className={`switcher-btn ${activeSection === "lawyer" ? "active" : ""}`}
              onClick={() => setActiveSection("lawyer")}
            >
              ⚖️ Lawyer & Client Portal
            </button>
            <button
              className={`switcher-btn ${activeSection === "sub_registrar" ? "active registrar" : ""}`}
              onClick={() => setActiveSection("sub_registrar")}
            >
              🏛️ Sub-Registrar Govt Portal
            </button>
          </div>
        </div>
      </div>

      <main>
        {/* If not logged in, prompt Auth Page directly or let user explore */}
        {!user ? (
          <section className="auth-hero-section">
            <div className="auth-hero-header">
              <div className="eyebrow">Government of Karnataka — Revenue & Land Record Verification</div>
              <h1>Welcome to LandGuard AI</h1>
              <p>Sign in with your Advocate or Sub-Registrar credentials, or create a new account to continue.</p>
            </div>
            <div className="auth-page-wrapper">
              <AuthPage />
            </div>
          </section>
        ) : (
          <>
            {/* Lawyer Section Tabs */}
            {activeSection === "lawyer" && activeTab === "verification" && (
              <>
                <section className="hero">
                  <div>
                    <div className="eyebrow">Government of Karnataka — Revenue & Legal Services</div>
                    <h1>LandGuard AI<br />Document Verification Portal</h1>
                  </div>
                  <p>Securely verify land records (RTC, Sale Deed, Mutation), inspect AI fraud confidence scores, and run legal due diligence checks.</p>
                </section>

                {error && <div className="error-banner">{error}</div>}
                <div className="workspace">
                  <UploadForm busy={busy} onSubmit={submit} />
                  <ResultPanel job={job} />
                </div>
              </>
            )}

            {activeSection === "lawyer" && activeTab === "transfer" && (
              <section className="tab-section">
                <div className="workspace-single">
                  <TransferForm />
                </div>
              </section>
            )}

            {/* Sub-Registrar Section Tab */}
            {activeSection === "sub_registrar" && activeTab === "registrar" && (
              <section className="tab-section">
                <div className="workspace-single">
                  <RegistrarPortal />
                </div>
              </section>
            )}

            {/* Shared Tab: Provenance Explorer */}
            {activeTab === "provenance" && (
              <section className="tab-section">
                <div className="workspace-single">
                  <ProvenanceExplorer />
                </div>
              </section>
            )}
          </>
        )}
      </main>

      <footer>Decision support only - not a substitute for official land records or legal due diligence.</footer>

      {/* Login / Auth Modal */}
      <LoginModal isOpen={isAuthModalOpen} onClose={() => setIsAuthModalOpen(false)} />
    </>
  );
}
