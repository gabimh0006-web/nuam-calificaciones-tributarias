import { useEffect, useState } from "react";
import { api } from "../api/client";

const COLUMNAS = Array.from({ length: 12 }, (_, i) => i + 8); // 8..19

export default function FormularioCalificacion({ calificacion, onCerrar, onGuardado }) {
  const esNuevo = !calificacion?.id;
  const [instrumentos, setInstrumentos] = useState([]);
  const [instrumentoId, setInstrumentoId] = useState(calificacion?.instrumento || "");
  const [codigoNuevo, setCodigoNuevo] = useState("");
  const [fecha, setFecha] = useState(calificacion?.fecha || "");
  const [montos, setMontos] = useState(() => {
    const m = {};
    (calificacion?.valores || []).forEach((v) => { m[v.columna] = v.monto; });
    return m;
  });
  const [error, setError] = useState("");
  const [guardando, setGuardando] = useState(false);

  useEffect(() => { api.listarInstrumentos().then(setInstrumentos).catch(() => {}); }, []);

  const totalIngresado = Object.values(montos).reduce((a, b) => a + (Number(b) || 0), 0);

  const guardar = async (e) => {
    e.preventDefault();
    setError("");
    setGuardando(true);
    try {
      let instId = instrumentoId;
      if (!instId && codigoNuevo) {
        const nuevo = await api.crearInstrumento({ codigo: codigoNuevo, nombre: codigoNuevo });
        instId = nuevo.id;
      }
      const valores = COLUMNAS
        .filter((c) => montos[c] !== undefined && montos[c] !== "")
        .map((c) => ({ columna: c, monto: Number(montos[c]) }));

      const datos = { instrumento: instId, fecha, valores };
      if (esNuevo) await api.crearCalificacion(datos);
      else await api.editarCalificacion(calificacion.id, datos);
      onGuardado();
    } catch (err) {
      setError(err.detalle?.valores?.[0] || err.message);
    } finally {
      setGuardando(false);
    }
  };

  return (
    <div className="modal-fondo" onClick={onCerrar}>
      <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={guardar}>
        <h3>{esNuevo ? "Nueva calificación" : "Editar calificación"}</h3>

        {esNuevo && (
          <>
            <label>Instrumento existente</label>
            <select value={instrumentoId} onChange={(e) => setInstrumentoId(e.target.value)}>
              <option value="">— o crear uno nuevo abajo —</option>
              {instrumentos.map((i) => <option key={i.id} value={i.id}>{i.codigo} — {i.nombre}</option>)}
            </select>
            {!instrumentoId && (
              <>
                <label>Código de instrumento nuevo</label>
                <input value={codigoNuevo} onChange={(e) => setCodigoNuevo(e.target.value)} placeholder="CL0000001234" />
              </>
            )}
          </>
        )}

        <label>Fecha</label>
        <input type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} required />

        <label>Montos por columna (DJ1948, 8 a 19)</label>
        <p className="ayuda">El factor de cada columna se calcula automáticamente al guardar.</p>
        <div className="grid-columnas">
          {COLUMNAS.map((c) => (
            <div key={c} className="campo-columna">
              <span>col. {c}</span>
              <input
                type="number" min="0" step="1"
                value={montos[c] ?? ""}
                onChange={(e) => setMontos({ ...montos, [c]: e.target.value })}
              />
            </div>
          ))}
        </div>
        <p className="ayuda">Total ingresado: {totalIngresado.toLocaleString("es-CL")}</p>

        {error && <p className="error">{String(error)}</p>}

        <div className="acciones-modal">
          <button type="button" className="secundario" onClick={onCerrar}>Cancelar</button>
          <button type="submit" disabled={guardando || !fecha}>{guardando ? "Guardando..." : "Guardar"}</button>
        </div>
      </form>
    </div>
  );
}
