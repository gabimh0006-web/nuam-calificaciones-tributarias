import { createContext, useContext, useState } from "react";
import { api } from "../api/client";

const AuthContext = createContext(null);

const PERMISOS = {
  analista: ["ver", "editar"],
  jefe: ["ver", "editar", "carga_masiva"],
  auditor: ["ver", "auditoria"],
  admin: ["ver", "auditoria", "usuarios"],
};

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(() => {
    try {
      return JSON.parse(sessionStorage.getItem("nuam_usuario") || "null");
    } catch {
      return null;
    }
  });

  const login = async (username, password) => {
    const datos = await api.login(username, password);
    sessionStorage.setItem("nuam_usuario", JSON.stringify(datos));
    setUsuario(datos);
    return datos;
  };

  const logout = () => {
    api.logout();
    sessionStorage.removeItem("nuam_usuario");
    setUsuario(null);
  };

  const puede = (permiso) => !!usuario && (PERMISOS[usuario.rol] || []).includes(permiso);

  return (
    <AuthContext.Provider value={{ usuario, login, logout, puede }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
