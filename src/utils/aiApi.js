// Calls the Django backend for LLM text and file uploads. API keys for Groq/Gemini/Pinata live on the
// server only (they used to be VITE_* variables, which Vite copies into the public JavaScript bundle).
import { getAuthToken } from './handleToken';

const API_URL = import.meta.env.VITE_API_URL;

export async function completeText(prompt, temperature = 0.2) {
  const res = await fetch(`${API_URL}/ai/complete/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Token ${getAuthToken()}` },
    body: JSON.stringify({ prompt, temperature }),
  });
  if (!res.ok) throw new Error(`AI request failed: ${res.status}`);
  const data = await res.json();
  return data.content || '';
}

// Resolves to the uploaded file's URL, or null if the upload failed.
export async function uploadFile(file) {
  const form = new FormData();
  form.append('file', file);
  try {
    const res = await fetch(`${API_URL}/ai/upload/`, {
      method: 'POST',
      headers: { Authorization: `Token ${getAuthToken()}` },
      body: form,
    });
    if (!res.ok) return null;
    return (await res.json()).url || null;
  } catch {
    return null;
  }
}
