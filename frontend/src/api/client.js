// Thin API client for the Resume Parser backend.
// In dev, Vite proxies these paths to the FastAPI server (see vite.config.js).
// In production (served by FastAPI), they are same-origin already.

const BASE = import.meta.env.VITE_API_BASE_URL || "";

/**
 * Upload a resume file and return the parsed result.
 * @param {File} file
 * @returns {Promise<object>} the UploadResponse body
 * @throws {Error} with `.status` set on non-2xx responses
 */
export async function uploadResume(file) {
  const form = new FormData();
  form.append("file", file, file.name);

  const res = await fetch(`${BASE}/api/upload`, { method: "POST", body: form });

  let body = {};
  try {
    body = await res.json();
  } catch {
    /* non-JSON response */
  }

  if (!res.ok) {
    const err = new Error(body.detail || `Request failed (${res.status})`);
    err.status = res.status;
    throw err;
  }
  return body;
}

/**
 * Fetch a previously parsed resume by id.
 * @param {string} documentId
 */
export async function fetchResume(documentId) {
  const res = await fetch(`${BASE}/api/resume/${encodeURIComponent(documentId)}`);
  if (!res.ok) {
    const err = new Error(res.status === 404 ? "Resume not found" : `Request failed (${res.status})`);
    err.status = res.status;
    throw err;
  }
  return res.json();
}
