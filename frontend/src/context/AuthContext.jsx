import React, { createContext, useContext, useState, useEffect } from "react";
import { loginUser, registerUser, getMe } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem("landguard_auth");
    if (saved) {
      try { return JSON.parse(saved); } catch (e) { return null; }
    }
    return null;
  });

  const [token, setToken] = useState(() => localStorage.getItem("landguard_token") || "");
  const [activeSection, setActiveSection] = useState(() => user?.role || "lawyer");
  const [loading, setLoading] = useState(false);

  // Validate token on initial load
  useEffect(() => {
    if (token && !user) {
      getMe()
        .then((userData) => {
          setUser(userData);
          setActiveSection(userData.role);
          localStorage.setItem("landguard_auth", JSON.stringify(userData));
        })
        .catch(() => {
          logout();
        });
    }
  }, [token]);

  const loginWithCredentials = async (username, password) => {
    setLoading(true);
    try {
      const res = await loginUser(username, password);
      setToken(res.token);
      setUser(res.user);
      setActiveSection(res.user.role);
      localStorage.setItem("landguard_token", res.token);
      localStorage.setItem("landguard_auth", JSON.stringify(res.user));
      return res.user;
    } finally {
      setLoading(false);
    }
  };

  const registerAccount = async (formData) => {
    setLoading(true);
    try {
      const res = await registerUser(formData);
      setToken(res.token);
      setUser(res.user);
      setActiveSection(res.user.role);
      localStorage.setItem("landguard_token", res.token);
      localStorage.setItem("landguard_auth", JSON.stringify(res.user));
      return res.user;
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    setUser(null);
    setToken("");
    localStorage.removeItem("landguard_token");
    localStorage.removeItem("landguard_auth");
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        activeSection,
        setActiveSection,
        loading,
        loginWithCredentials,
        registerAccount,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
