import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const DEMO_USUARIOS = [
  { correo: "analista@andes.cl", rol: "Analista tributario" },
  { correo: "jefe@andes.cl", rol: "Jefe de operaciones" },
  { correo: "auditor@andes.cl", rol: "Auditor de cumplimiento" },
  { correo: "admin@andes.cl", rol: "Administrador nuam" },
];

export default function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [cargando, setCargando] = useState(false);
  const { login } = useAuth();
  const navegar = useNavigate();

  const enviar = async (e) => {
    e.preventDefault();
    setError("");
    setCargando(true);
    try {
      await login(username, password);
      navegar("/calificaciones");
    } catch (err) {
      setError(err.message);
    } finally {
      setCargando(false);
    }
  };

  return (
    <div className="pantalla-login">
      <form className="tarjeta-login" onSubmit={enviar}>
        <h1>nuam</h1>
        <p className="subtitulo">Mantenedor de Calificaciones Tributarias</p>

        <label>Correo</label>
        <input value={username} onChange={(e) => setUsername(e.target.value)} type="email" required />

        <label>Contraseña</label>
        <input value={password} onChange={(e) => setPassword(e.target.value)} type="password" required />

        {error && <p className="error">{error}</p>}

        <button type="submit" disabled={cargando}>{cargando ? "Ingresando..." : "Ingresar"}</button>

        <p className="ayuda">Usuarios de demostración (contraseña: Demo.2026!)</p>
        <ul className="lista-demo">
          {DEMO_USUARIOS.map((u) => (
            <li key={u.correo} onClick={() => { setUsername(u.correo); setPassword("Demo.2026!"); }}>
              <b>{u.correo}</b> — {u.rol}
            </li>
          ))}
        </ul>
      </form>
    </div>
  );
}
