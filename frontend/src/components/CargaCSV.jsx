import { useState } from "react";
import { api } from "../api/client";

export default function CargaCSV({ onCerrar, onCargado }) {
  const [archivo, setArchivo] = useState(null);
  const [resultado, setResultado] = useState(null);
  const [error, setError] = useState("");
  const [cargando, setCargando] = useState(false);

  const enviar = async (e) => {
    e.preventDefault();
    setError(""); setResultado(null); setCargando(true);
    try {
      const r = await api.cargarCSV(archivo);
      setResultado(r);
    } catch (err) {
      setError(err.detalle?.error || err.message);
    } finally {
      setCargando(false);
    }
  };

  return (
    <div className="modal-fondo" onClick={onCerrar}>
      <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={enviar}>
        <h3>Carga masiva por CSV</h3>
        <p className="ayuda">Formato: codigo_instrumento, fecha (dd-mm-aaaa), columna (8-19), monto — una fila por columna.</p>
        <input type="file" accept=".csv" onChange={(e) => setArchivo(e.target.files[0])} required />

        {error && <p className="error">{error}</p>}
        {resultado && (
          <div className="resultado-csv">
            <p>Filas procesadas: {resultado.filas_procesadas}</p>
            <p>Instrumentos actualizados: {resultado.instrumentos_actualizados}</p>
            {resultado.errores.length > 0 && (
              <ul className="error">{resultado.errores.map((e, i) => <li key={i}>{e}</li>)}</ul>
            )}
          </div>
        )}

        <div className="acciones-modal">
          <button type="button" className="secundario" onClick={onCerrar}>Cerrar</button>
          {!resultado && <button type="submit" disabled={!archivo || cargando}>{cargando ? "Procesando..." : "Cargar"}</button>}
          {resultado && <button type="button" onClick={onCargado}>Listo, ver cambios</button>}
        </div>
      </form>
    </div>
  );
}
