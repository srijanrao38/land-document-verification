const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

function getAuthHeaders() {
  const saved = localStorage.getItem("landguard_token");
  return saved ? { Authorization: `Bearer ${saved}` } : {};
}

async function parseResponse(response) {
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : {};
  if (!response.ok) {
    const values = Object.values(payload).flat().map(String).join(" ");
    throw new Error(payload.detail || values || `Request failed (${response.status})`);
  }
  return payload;
}

export async function loginUser(username, password) {
  const response = await fetch(`${API_BASE}/auth/login/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  return parseResponse(response);
}

export async function registerUser({ username, password, email, role, fullName, officialId }) {
  const response = await fetch(`${API_BASE}/auth/register/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      username,
      password,
      email,
      role,
      full_name: fullName,
      official_id: officialId,
    }),
  });
  return parseResponse(response);
}

export async function getMe() {
  const response = await fetch(`${API_BASE}/auth/me/`, {
    headers: getAuthHeaders(),
  });
  return parseResponse(response);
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
  const response = await fetch(`${API_BASE}/verifications/`, {
    method: "POST",
    headers: getAuthHeaders(),
    body,
  });
  return parseResponse(response);
}

export async function getCapabilities() {
  return parseResponse(await fetch(`${API_BASE}/capabilities/`));
}

export function reportUrl(id) {
  return `${API_BASE}/verifications/${id}/report.pdf`;
}

export async function listTransfers() {
  return parseResponse(await fetch(`${API_BASE}/transfers/`, { headers: getAuthHeaders() }));
}

export async function createTransfer({ surveyNumber, sellerName, buyerName, file }) {
  const body = new FormData();
  body.append("survey_number", surveyNumber);
  body.append("seller_name", sellerName);
  body.append("buyer_name", buyerName);
  body.append("uploaded_file", file);
  const response = await fetch(`${API_BASE}/transfers/`, {
    method: "POST",
    headers: getAuthHeaders(),
    body,
  });
  return parseResponse(response);
}

export async function approveTransfer(id, notes, registrarId) {
  const response = await fetch(`${API_BASE}/transfers/${id}/approve/`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    body: JSON.stringify({ registrar_notes: notes, registrar_id: registrarId }),
  });
  return parseResponse(response);
}

export async function rejectTransfer(id, notes) {
  const response = await fetch(`${API_BASE}/transfers/${id}/reject/`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    body: JSON.stringify({ registrar_notes: notes }),
  });
  return parseResponse(response);
}

export async function getProvenance(surveyNumber) {
  return parseResponse(await fetch(`${API_BASE}/provenance/${surveyNumber}/`, { headers: getAuthHeaders() }));
}

export function transferReportUrl(id) {
  return `${API_BASE}/transfers/${id}/report.pdf`;
}

export async function downloadPdfReport(url, defaultFilename = "verification-report.pdf") {
  const response = await fetch(url, {
    headers: getAuthHeaders(),
  });
  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Report download failed (${response.status}): ${errorText}`);
  }
  const blobData = await response.blob();
  const pdfBlob = new Blob([blobData], { type: "application/pdf" });
  
  const cleanName = defaultFilename.replace(/[\/\\:*?"<>|]/g, "_");
  const filename = cleanName.endsWith(".pdf") ? cleanName : `${cleanName}.pdf`;

  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onloadend = () => {
      try {
        const dataUrl = reader.result;
        const link = document.createElement("a");
        link.href = dataUrl;
        link.download = filename;
        link.setAttribute("download", filename);
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        resolve();
      } catch (err) {
        reject(err);
      }
    };
    reader.onerror = reject;
    reader.readAsDataURL(pdfBlob);
  });
}

export async function openPdfInNewTab(url) {
  const inlineUrl = url.includes("?") ? `${url}&inline=true` : `${url}?inline=true`;
  const response = await fetch(inlineUrl, {
    headers: getAuthHeaders(),
  });
  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Report preview failed (${response.status}): ${errorText}`);
  }
  const blobData = await response.blob();
  const pdfBlob = new Blob([blobData], { type: "application/pdf" });
  const blobUrl = window.URL.createObjectURL(pdfBlob);
  window.open(blobUrl, "_blank");
}
