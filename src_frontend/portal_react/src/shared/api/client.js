const DEFAULT_API_URL = "http://localhost:8003";

function normalizeErrorMessage(detail, status) {
  if (!detail) {
    return `Erro HTTP ${status}`;
  }
  if (typeof detail === "string") {
    return detail;
  }
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (typeof item === "string") {
          return item;
        }
        if (item && typeof item === "object") {
          return item.msg || item.message || JSON.stringify(item);
        }
        return String(item);
      })
      .filter(Boolean);
    return messages.join(" | ") || `Erro HTTP ${status}`;
  }
  if (typeof detail === "object") {
    return detail.message || detail.msg || JSON.stringify(detail);
  }
  return String(detail);
}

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

  let response;
  try {
    response = await fetch(`${baseUrl}${path}`, {
      ...fetchOptions
    });
  } catch {
    throw new Error(`Falha de conexao com a API em ${baseUrl}. Verifique se o backend esta ativo e se o CORS/porta estao corretos.`);
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const message = normalizeErrorMessage(data?.detail, response.status);
    throw new Error(message);
  }

  return data;
}
