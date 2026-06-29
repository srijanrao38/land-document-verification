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
