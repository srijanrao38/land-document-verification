import React, { useState } from "react";
import { useAuth } from "../context/AuthContext";

export default function AuthPage({ onSuccess, isModal = false, onClose }) {
  const { loginWithCredentials, registerAccount, loading } = useAuth();
  const [mode, setMode] = useState("login"); // 'login' or 'register'
  const [error, setError] = useState("");

  // Login form fields
  const [loginUsername, setLoginUsername] = useState("");
  const [loginPassword, setLoginPassword] = useState("");

  // Register form fields
  const [regUsername, setRegUsername] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regFullName, setRegFullName] = useState("");
  const [regRole, setRegRole] = useState("lawyer");
  const [regOfficialId, setRegOfficialId] = useState("");

  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await loginWithCredentials(loginUsername, loginPassword);
      if (onSuccess) onSuccess();
      if (onClose) onClose();
    } catch (err) {
      setError(err.message || "Failed to log in. Check credentials.");
    }
  };

  const handleRegisterSubmit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await registerAccount({
        username: regUsername,
        password: regPassword,
        email: regEmail,
        fullName: regFullName,
        role: regRole,
        officialId: regOfficialId,
      });
      if (onSuccess) onSuccess();
      if (onClose) onClose();
    } catch (err) {
      setError(err.message || "Failed to register account.");
    }
  };

  const fillDemoAccount = (username, password) => {
    setMode("login");
    setLoginUsername(username);
    setLoginPassword(password);
    setError("");
  };

  const content = (
    <div className="auth-container-card">
      <div className="auth-tabs-header">
        <button
          className={`auth-tab-btn ${mode === "login" ? "active" : ""}`}
          onClick={() => { setMode("login"); setError(""); }}
        >
          Sign In
        </button>
        <button
          className={`auth-tab-btn ${mode === "register" ? "active" : ""}`}
          onClick={() => { setMode("register"); setError(""); }}
        >
          Create Account
        </button>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {mode === "login" ? (
        <form onSubmit={handleLoginSubmit} className="form-layout auth-form">
          <div className="form-group">
            <label htmlFor="login-username">Username</label>
            <input
              id="login-username"
              type="text"
              placeholder="e.g. advocate_rajesh"
              value={loginUsername}
              onChange={(e) => setLoginUsername(e.target.value)}
              required
              disabled={loading}
            />
          </div>

          <div className="form-group">
            <label htmlFor="login-password">Password</label>
            <input
              id="login-password"
              type="password"
              placeholder="••••••••"
              value={loginPassword}
              onChange={(e) => setLoginPassword(e.target.value)}
              required
              disabled={loading}
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={loading}>
            {loading ? "Authenticating..." : "Sign In →"}
          </button>

          {/* Quick Demo Fill Buttons */}
          <div className="demo-accounts-box">
            <span className="demo-box-title">Quick Demo Login:</span>
            <div className="demo-btns-grid">
              <button
                type="button"
                className="btn-demo-fill lawyer"
                onClick={() => fillDemoAccount("advocate_rajesh", "password123")}
              >
                ⚖️ Lawyer (advocate_rajesh)
              </button>
              <button
                type="button"
                className="btn-demo-fill registrar"
                onClick={() => fillDemoAccount("registrar_sharma", "password123")}
              >
                🏛️ Sub-Registrar (registrar_sharma)
              </button>
            </div>
          </div>
        </form>
      ) : (
        <form onSubmit={handleRegisterSubmit} className="form-layout auth-form">
          <div className="role-selector-group">
            <label className="form-group-label">Select Account Role:</label>
            <div className="role-options-grid">
              <div
                className={`role-option-card ${regRole === "lawyer" ? "selected" : ""}`}
                onClick={() => setRegRole("lawyer")}
              >
                <span className="role-icon">⚖️</span>
                <strong>Lawyer & Client</strong>
                <span className="role-desc">Verify deeds, submit transfer applications & title provenance</span>
              </div>
              <div
                className={`role-option-card ${regRole === "sub_registrar" ? "selected" : ""}`}
                onClick={() => setRegRole("sub_registrar")}
              >
                <span className="role-icon">🏛️</span>
                <strong>Sub-Registrar Officer</strong>
                <span className="role-desc">Official government transfer review & ledger authorization</span>
              </div>
            </div>
          </div>

          <div className="field-grid">
            <label>
              <span>Full Name</span>
              <input
                type="text"
                placeholder="Adv. Srijan Rao"
                value={regFullName}
                onChange={(e) => setRegFullName(e.target.value)}
                required
                disabled={loading}
              />
            </label>
            <label>
              <span>Username</span>
              <input
                type="text"
                placeholder="srijan_lawyer"
                value={regUsername}
                onChange={(e) => setRegUsername(e.target.value)}
                required
                disabled={loading}
              />
            </label>
          </div>

          <div className="field-grid">
            <label>
              <span>Email Address</span>
              <input
                type="email"
                placeholder="srijan@karnataka.gov.in"
                value={regEmail}
                onChange={(e) => setRegEmail(e.target.value)}
                required
                disabled={loading}
              />
            </label>
            <label>
              <span>Password</span>
              <input
                type="password"
                placeholder="••••••••"
                value={regPassword}
                onChange={(e) => setRegPassword(e.target.value)}
                required
                disabled={loading}
              />
            </label>
          </div>

          <div className="form-group">
            <label htmlFor="reg-id">Bar Council License / Official Badge ID (Optional)</label>
            <input
              id="reg-id"
              type="text"
              placeholder={regRole === "lawyer" ? "e.g. KAR/4892/2024" : "e.g. REG-OFFICER-09"}
              value={regOfficialId}
              onChange={(e) => setRegOfficialId(e.target.value)}
              disabled={loading}
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={loading}>
            {loading ? "Creating Account..." : "Register & Sign In →"}
          </button>
        </form>
      )}
    </div>
  );

  if (isModal) {
    return (
      <div className="modal-backdrop" onClick={onClose}>
        <div className="modal-content auth-modal-fullscreen" onClick={(e) => e.stopPropagation()}>
          <div className="modal-header">
            <h2>Authentication Portal</h2>
            <button className="modal-close" onClick={onClose}>&times;</button>
          </div>
          {content}
        </div>
      </div>
    );
  }

  return content;
}
