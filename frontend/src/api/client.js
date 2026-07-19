const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

async function parseResponse(response) {
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : {};
  if (!response.ok) {
    const values = Object.values(payload).flat().map(String).join(" ");
    throw new Error(payload.detail || values || `Request failed (${response.status})`);
  }
  return payload;
}

export async function createVerification({ file, documentType, fields }) {
  const body = new FormData();
  body.append("uploaded_file", file);
  body.append("document_type", documentType);
  const populatedFields = Object.fromEntries(
    Object.entries(fields).filter(([, value]) => value.trim()),
  );
  if (Object.keys(populatedFields).length) {
    body.append("input_fields", JSON.stringify(populatedFields));
  }
  const response = await fetch(`${API_BASE}/verifications/`, { method: "POST", body });
  return parseResponse(response);
}

export async function getCapabilities() {
  return parseResponse(await fetch(`${API_BASE}/capabilities/`));
}

export function reportUrl(id) {
  return `${API_BASE}/verifications/${id}/report/`;
}

export async function listTransfers() {
  return parseResponse(await fetch(`${API_BASE}/transfers/`));
}

export async function createTransfer({ surveyNumber, sellerName, buyerName, file }) {
  const body = new FormData();
  body.append("survey_number", surveyNumber);
  body.append("seller_name", sellerName);
  body.append("buyer_name", buyerName);
  body.append("uploaded_file", file);
  const response = await fetch(`${API_BASE}/transfers/`, { method: "POST", body });
  return parseResponse(response);
}

export async function approveTransfer(id, notes, registrarId) {
  const response = await fetch(`${API_BASE}/transfers/${id}/approve/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ registrar_notes: notes, registrar_id: registrarId }),
  });
  return parseResponse(response);
}

export async function rejectTransfer(id, notes) {
  const response = await fetch(`${API_BASE}/transfers/${id}/reject/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ registrar_notes: notes }),
  });
  return parseResponse(response);
}

export async function getProvenance(surveyNumber) {
  return parseResponse(await fetch(`${API_BASE}/provenance/${surveyNumber}/`));
}

export function transferReportUrl(id) {
  return `${API_BASE}/transfers/${id}/report/`;
}
