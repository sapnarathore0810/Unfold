const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1").replace(/\/$/, "");

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, options);
  } catch (error) {
    throw new Error("Cannot reach the Unfold backend. Confirm it is running locally.");
  }
  if (!response.ok) {
    let payload;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    const detail = payload?.detail;
    throw new Error(typeof detail === "string" ? detail : detail?.msg || `Request failed (${response.status}).`);
  }
  return response;
}

export const api = {
  health: () => request("/health").then((r) => r.json()),
  dashboard: () => request("/dashboard/stats").then((r) => r.json()),
  analytics: () => request("/analytics").then((r) => r.json()),
  evaluation: () => request("/evaluation").then((r) => r.json()),
  evaluationDetails: () => request("/evaluation/details").then((r) => r.json()),
  extendedEvaluation: () => request("/evaluation/extended").then((r) => r.json()),
  ocrInspection: (id, page) => request(`/documents/${id}/ocr/${page}`).then((r) => r.json()),
  preprocessingInspection: (id, page) => request(`/documents/${id}/preprocessing/${page}`).then((r) => r.json()),
  documents: (params = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== "" && value != null) query.set(key, value);
    });
    return request(`/documents${query.size ? `?${query}` : ""}`).then((r) => r.json());
  },
  document: (id) => request(`/documents/${id}`).then((r) => r.json()),
  upload: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/documents", { method: "POST", body: form }).then((r) => r.json());
  },
  reprocess: (id) => request(`/documents/${id}/reprocess`, { method: "POST" }).then((r) => r.json()),
  review: (id, correctedFields, lineItems) =>
    request(`/documents/${id}/review`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        corrected_fields: correctedFields,
        ...(lineItems !== undefined ? { line_items: lineItems } : {}),
      }),
    }).then((r) => r.json()),
  approve: (id) => request(`/documents/${id}/approve`, { method: "POST" }).then((r) => r.json()),
  deleteDocument: (id) => request(`/documents/${id}`, { method: "DELETE" }),
  previewUrl: (id) => `${API_BASE}/documents/${id}/preview`,
  downloadUrl: (id) => `${API_BASE}/documents/${id}/download`,
  ocrImageUrl: (id, page) => `${API_BASE}/documents/${id}/ocr/${page}/image`,
  preprocessingImageUrl: (id, page, name) =>
    `${API_BASE}/documents/${id}/preprocessing/${page}/image/${name}`,
  exportUrl: (id, format) => `${API_BASE}/documents/${id}/export?format=${format}`,
  batchExport: (ids, format) =>
    request("/exports/batch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ document_ids: ids, format }),
    }),
};
