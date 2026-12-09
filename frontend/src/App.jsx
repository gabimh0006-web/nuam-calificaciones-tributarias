import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import BarraNavegacion from "./components/BarraNavegacion";
import Login from "./pages/Login";
import Calificaciones from "./pages/Calificaciones";
import Auditoria from "./pages/Auditoria";
import "./estilos.css";

function RutaProtegida({ children, requiere }) {
  const { usuario, puede } = useAuth();
  if (!usuario) return <Navigate to="/" replace />;
  if (requiere && !puede(requiere)) return <Navigate to="/calificaciones" replace />;
  return children;
}

function Layout() {
  return (
    <>
      <BarraNavegacion />
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/calificaciones" element={<RutaProtegida><Calificaciones /></RutaProtegida>} />
        <Route path="/auditoria" element={<RutaProtegida requiere="auditoria"><Auditoria /></RutaProtegida>} />
      </Routes>
    </>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Layout />
      </BrowserRouter>
    </AuthProvider>
  );
}
