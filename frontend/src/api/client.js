const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

function getTokens() {
  try {
    return JSON.parse(localStorage.getItem("nuam_tokens") || "null");
  } catch {
    return null;
  }
}

function setTokens(tokens) {
  localStorage.setItem("nuam_tokens", JSON.stringify(tokens));
}

function clearTokens() {
  localStorage.removeItem("nuam_tokens");
}

async function refrescarToken() {
  const tokens = getTokens();
  if (!tokens?.refresh) throw new Error("Sin sesión");
  const resp = await fetch(`${BASE_URL}/auth/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh: tokens.refresh }),
  });
  if (!resp.ok) {
    clearTokens();
    throw new Error("Sesión expirada");
  }
  const data = await resp.json();
  setTokens({ ...tokens, access: data.access });
  return data.access;
}

async function pedir(ruta, opciones = {}, reintentar = true) {
  const tokens = getTokens();
  const headers = { ...(opciones.headers || {}) };
  if (!(opciones.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  if (tokens?.access) headers["Authorization"] = `Bearer ${tokens.access}`;

  const resp = await fetch(`${BASE_URL}${ruta}`, { ...opciones, headers });

  if (resp.status === 401 && reintentar && tokens?.refresh) {
    await refrescarToken();
    return pedir(ruta, opciones, false);
  }

  if (!resp.ok) {
    let detalle;
    try { detalle = await resp.json(); } catch { detalle = null; }
    const error = new Error(detalle?.detail || detalle?.error || `Error ${resp.status}`);
    error.status = resp.status;
    error.detalle = detalle;
    throw error;
  }
  if (resp.status === 204) return null;
  return resp.json();
}

export const api = {
  async login(username, password) {
    const resp = await fetch(`${BASE_URL}/auth/login/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    if (!resp.ok) {
      const data = await resp.json().catch(() => ({}));
      throw new Error(data.detail || "Credenciales inválidas.");
    }
    const data = await resp.json();
    setTokens({ access: data.access, refresh: data.refresh });
    return { username: data.username, rol: data.rol };
  },
  logout: clearTokens,
  estaAutenticado: () => !!getTokens()?.access,

  listarCalificaciones: () => pedir("/calificaciones/"),
  crearCalificacion: (datos) => pedir("/calificaciones/", { method: "POST", body: JSON.stringify(datos) }),
  editarCalificacion: (id, datos) => pedir(`/calificaciones/${id}/`, { method: "PUT", body: JSON.stringify(datos) }),
  eliminarCalificacion: (id) => pedir(`/calificaciones/${id}/`, { method: "DELETE" }),
  listarInstrumentos: () => pedir("/instrumentos/"),
  crearInstrumento: (datos) => pedir("/instrumentos/", { method: "POST", body: JSON.stringify(datos) }),
  cargarCSV: (archivo) => {
    const form = new FormData();
    form.append("archivo", archivo);
    return pedir("/calificaciones/carga-csv/", { method: "POST", body: form });
  },
  listarAuditoria: () => pedir("/auditoria/"),
  listarUsuarios: () => pedir("/usuarios/"),
  desbloquearUsuario: (id) => pedir(`/usuarios/${id}/desbloquear/`, { method: "POST" }),
};
