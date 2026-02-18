/**
 * API Client con soporte para autenticación JWT.
 */
const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

// Almacenamiento de tokens
const TOKEN_KEY = "access_token";
const REFRESH_TOKEN_KEY = "refresh_token";
const USER_KEY = "user";

export function getAccessToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function getStoredUser() {
  const user = localStorage.getItem(USER_KEY);
  return user ? JSON.parse(user) : null;
}

export function setTokens(accessToken, refreshToken, user) {
  localStorage.setItem(TOKEN_KEY, accessToken);
  localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearTokens() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

/**
 * Intenta refrescar el access token usando el refresh token.
 */
async function refreshAccessToken() {
  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    throw new Error("No hay refresh token");
  }

  const response = await fetch(`${API_BASE}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });

  if (!response.ok) {
    clearTokens();
    throw new Error("Sesión expirada");
  }

  const data = await response.json();
  const user = getStoredUser();
  setTokens(data.access_token, refreshToken, user);
  return data.access_token;
}

/**
 * Realiza una petición API con autenticación automática.
 */
export async function apiRequest(path, options = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 30000);

  const makeRequest = async (token) => {
    const headers = {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    };

    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE}${path}`, {
      signal: controller.signal,
      headers,
      ...options,
    });

    return response;
  };

  try {
    let token = getAccessToken();
    let response = await makeRequest(token);

    // Si el token expiró, intentar refrescar
    if (response.status === 401 && token) {
      try {
        token = await refreshAccessToken();
        response = await makeRequest(token);
      } catch {
        clearTokens();
        throw new Error("Sesión expirada. Por favor, iniciá sesión nuevamente.");
      }
    }

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.detail || "Error en la solicitud");
    }
    return data;
  } catch (error) {
    // Mejorar mensajes de error de red
    if (error.name === 'AbortError') {
      throw new Error("La solicitud tardó demasiado. Verificá tu conexión.");
    }
    if (error.message === 'Failed to fetch' || error.name === 'TypeError') {
      throw new Error("No se pudo conectar al servidor. Asegurate que el backend esté corriendo en http://localhost:8000");
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

// =============================================================================
// AUTH API
// =============================================================================

export async function registro(data) {
  return apiRequest("/auth/registro", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function verificarCodigo(userId, type, codigo) {
  return apiRequest("/auth/verificar", {
    method: "POST",
    body: JSON.stringify({ user_id: userId, type, codigo }),
  });
}

export async function reenviarCodigo(userId, type) {
  return apiRequest("/auth/reenviar-codigo", {
    method: "POST",
    body: JSON.stringify({ user_id: userId, type }),
  });
}

export async function loginStep1(email, password) {
  return apiRequest("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function loginVerify(userId, codigo) {
  const data = await apiRequest("/auth/login-verify", {
    method: "POST",
    body: JSON.stringify({ user_id: userId, codigo }),
  });
  setTokens(data.access_token, data.refresh_token, data.user);
  return data;
}

export async function loginReenviarCodigo(userId) {
  return apiRequest("/auth/login-reenviar", {
    method: "POST",
    body: JSON.stringify({ user_id: userId, type: "login" }),
  });
}

export async function logUxEvent(eventName, payload = {}) {
  try {
    return await apiRequest("/auth/ux-event", {
      method: "POST",
      body: JSON.stringify({
        event_name: eventName,
        ...payload,
      }),
    });
  } catch {
    return null;
  }
}

// Backward compat alias
export async function login(email, password) {
  return loginStep1(email, password);
}

export async function logout() {
  const refreshToken = getRefreshToken();
  if (refreshToken) {
    try {
      await apiRequest("/auth/logout", {
        method: "POST",
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
    } catch {
      // Ignorar errores de logout
    }
  }
  clearTokens();
}
