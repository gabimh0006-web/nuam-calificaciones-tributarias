import { useEffect, useState } from "react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import FormularioCalificacion from "../components/FormularioCalificacion";
import CargaCSV from "../components/CargaCSV";

export default function Calificaciones() {
  const [lista, setLista] = useState([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");
  const [editando, setEditando] = useState(null); // null = cerrado, {} = nuevo, {...} = editar
  const [mostrarCarga, setMostrarCarga] = useState(false);
  const { puede } = useAuth();

  const cargar = async () => {
    setCargando(true);
    try {
      setLista(await api.listarCalificaciones());
      setError("");
    } catch (err) {
      setError(err.message);
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => { cargar(); }, []);

  const eliminar = async (id) => {
    if (!confirm("¿Eliminar esta calificación? Esta acción no se puede deshacer.")) return;
    await api.eliminarCalificacion(id);
    cargar();
  };

  return (
    <div className="contenedor">
      <div className="encabezado-seccion">
        <h2>Calificaciones tributarias</h2>
        {puede("editar") && (
          <div className="acciones">
            <button onClick={() => setEditando({})}>+ Nueva calificación</button>
            {puede("carga_masiva") && <button className="secundario" onClick={() => setMostrarCarga(true)}>Carga CSV</button>}
          </div>
        )}
      </div>

      {error && <p className="error">{error}</p>}
      {cargando ? <p>Cargando...</p> : (
        <div className="tabla-wrapper"><table className="tabla">
          <thead>
            <tr>
              <th>Instrumento</th><th>Fecha</th><th>Suma de factores</th><th>Columnas con monto</th>
              {puede("editar") && <th></th>}
            </tr>
          </thead>
          <tbody>
            {lista.map((c) => (
              <tr key={c.id}>
                <td>{c.instrumento_codigo}</td>
                <td>{c.fecha}</td>
                <td className={Number(c.suma_factores) > 1 ? "alerta" : ""}>{c.suma_factores}</td>
                <td>{c.valores.map((v) => `col.${v.columna}: ${v.factor}`).join("  ·  ")}</td>
                {puede("editar") && (
                  <td className="col-acciones">
                    <button onClick={() => setEditando(c)}>Editar</button>
                    <button className="peligro" onClick={() => eliminar(c.id)}>Eliminar</button>
                  </td>
                )}
              </tr>
            ))}
            {lista.length === 0 && <tr><td colSpan={5}>Sin calificaciones registradas.</td></tr>}
          </tbody>
        </table></div>
      )}

      {editando !== null && (
        <FormularioCalificacion
          calificacion={editando}
          onCerrar={() => setEditando(null)}
          onGuardado={() => { setEditando(null); cargar(); }}
        />
      )}
      {mostrarCarga && (
        <CargaCSV onCerrar={() => setMostrarCarga(false)} onCargado={() => { setMostrarCarga(false); cargar(); }} />
      )}
    </div>
  );
}
