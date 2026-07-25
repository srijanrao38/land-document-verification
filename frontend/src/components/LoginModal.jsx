import React from "react";
import AuthPage from "./AuthPage";

export default function LoginModal({ isOpen, onClose }) {
  if (!isOpen) return null;
  return <AuthPage isModal={true} onClose={onClose} />;
}
