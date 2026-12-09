import { useEffect, useState } from "react";
import { api } from "../api/client";

export default function Auditoria() {
  const [registros, setRegistros] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api.listarAuditoria().then(setRegistros).catch((e) => setError(e.message));
  }, []);

  return (
    <div className="contenedor">
      <h2>Bitácora de auditoría</h2>
      {error && <p className="error">{error}</p>}
      <div className="tabla-wrapper"><table className="tabla">
        <thead><tr><th>Fecha/hora</th><th>Usuario</th><th>Acción</th><th>Entidad</th><th>Detalle</th></tr></thead>
        <tbody>
          {registros.map((r) => (
            <tr key={r.id}>
              <td>{new Date(r.creado_en).toLocaleString("es-CL")}</td>
              <td>{r.usuario_nombre || "—"}</td>
              <td>{r.accion}</td>
              <td>{r.entidad} {r.entidad_id ? `#${r.entidad_id}` : ""}</td>
              <td><code>{JSON.stringify(r.detalle)}</code></td>
            </tr>
          ))}
          {registros.length === 0 && <tr><td colSpan={5}>Sin registros.</td></tr>}
        </tbody>
      </table></div>
    </div>
  );
}
