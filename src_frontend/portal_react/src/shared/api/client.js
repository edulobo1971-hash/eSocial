const DEFAULT_API_URL = "http://localhost:8003";

export async function apiRequest(path, options = {}) {
  const baseUrl = options.baseUrl || import.meta.env.VITE_API_BASE_URL || DEFAULT_API_URL;
  const token = options.token;
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {})
  };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const fetchOptions = {
    ...options,
    headers
  };

  delete fetchOptions.baseUrl;
  delete fetchOptions.token;

  const response = await fetch(`${baseUrl}${path}`, {
    ...fetchOptions
  });

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const message = data?.detail || `Erro HTTP ${response.status}`;
    throw new Error(message);
  }

  return data;
}
