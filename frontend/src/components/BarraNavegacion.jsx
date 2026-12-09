import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function BarraNavegacion() {
  const { usuario, logout, puede } = useAuth();
  const navegar = useNavigate();

  if (!usuario) return null;

  return (
    <header className="barra-nav">
      <div className="marca">nuam</div>
      <nav>
        <Link to="/calificaciones">Calificaciones</Link>
        {puede("auditoria") && <Link to="/auditoria">Auditoría</Link>}
      </nav>
      <div className="usuario-actual">
        <span>{usuario.username} · {usuario.rol}</span>
        <button onClick={() => { logout(); navegar("/"); }}>Salir</button>
      </div>
    </header>
  );
}
