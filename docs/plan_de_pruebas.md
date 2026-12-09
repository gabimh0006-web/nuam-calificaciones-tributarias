# Plan de pruebas — Unidad 3

Proyecto Integrado TIHV43 · Mantenedor de Calificaciones Tributarias (nuam)
Gabriel Muñoz · INACAP Renca

> Alcance acotado a los casos de uso críticos, siguiendo la recomendación de
> la guía de la Unidad 3 (18 horas totales, priorizar módulos principales,
> pruebas manuales básicas en lugar de un framework de automatización pesado).
> Las pruebas automatizadas que sí se construyeron (pytest + Playwright) se
> ejecutan como apoyo, no como reemplazo del protocolo manual.

## 1. Alcance

| Tipo de prueba | Herramienta | Cantidad |
|---|---|---|
| Unitarias (lógica de cálculo de factores) | pytest | 8 |
| Integración de API (login, roles, CRUD, CSV, auditoría) | pytest + Django test client | 8 |
| Funcionales end-to-end (UI real, navegador) | Playwright | 8 |
| Manuales (protocolo abajo) | Ejecución directa | 6 |

## 2. Protocolo de pruebas manuales

Responsable: Gabriel Muñoz (único integrante del equipo). Entorno: backend y
frontend corriendo localmente con PostgreSQL real (`docker-compose up`, o
`python manage.py runserver` + `npm run dev` en desarrollo).

| # | Caso | Pasos | Resultado esperado | Resultado obtenido | Estado |
|---|------|-------|---------------------|----------------------|--------|
| PM01 | Login con credenciales correctas | Ingresar con `jefe@andes.cl` / `Demo.2026!` | Redirige a Calificaciones, muestra correo y rol en la barra | Igual a lo esperado | ✅ Aprobado |
| PM02 | Bloqueo por intentos fallidos | Ingresar 5 veces con clave incorrecta | Al 5° intento el usuario queda bloqueado; un 6° intento con clave correcta es rechazado | Igual a lo esperado (ver test automatizado `test_login_bloquea_tras_cinco_intentos_fallidos`) | ✅ Aprobado |
| PM03 | Cálculo de factores con caso real del cliente | Crear calificación con montos 52.277.431 / 17.400.052 / 30.322.517 en columnas 8, 9 y 11 | Factores 0.52277431 / 0.17400052 / 0.30322517, suma = 1 | Igual a lo esperado | ✅ Aprobado |
| PM04 | Restricción por rol (analista) | Ingresar como `analista@andes.cl` | No debe aparecer el botón "Carga CSV" ni acceso a Auditoría | Igual a lo esperado | ✅ Aprobado |
| PM05 | Restricción por rol (auditor) | Ingresar como `auditor@andes.cl` | Solo lectura: no aparece "+ Nueva calificación"; sí aparece "Auditoría" con el registro completo | Igual a lo esperado | ✅ Aprobado |
| PM06 | Carga masiva CSV con fila inválida | Subir un CSV con una fecha inexistente (31-02-2025) | El sistema rechaza esa fila y muestra el número de fila y el motivo exacto | Igual a lo esperado | ✅ Aprobado |

## 3. Comparación de resultados obtenidos vs. esperados (criterio 3.1.6.12)

Durante la ejecución no se encontraron discrepancias entre lo obtenido y lo
esperado en los 6 casos manuales ni en los 16 casos automatizados de backend.
Sí se corrigió, **antes** de esta ronda de pruebas, un defecto real heredado
de la Unidad 2 y vuelto a verificar aquí como prueba de regresión
(`test_ajuste_de_redondeo_seis_montos_iguales`): al calcular los factores de
6 montos iguales, la suma redondeada daba 1.00000002 en vez de 1. El ajuste
(sumar la diferencia de redondeo al factor mayor) se portó del PoC de la
Unidad 2 al backend real y queda cubierto por un test de regresión que
falla si alguien revierte la corrección.

No se detectaron discrepancias nuevas en el *producto* en esta unidad. Sí se
encontraron y corrigieron dos defectos en las propias pruebas automatizadas
durante su construcción (quedan documentados porque son parte del proceso
real, no se ocultan):

1. **Excepción mal tipada en el login**: al lanzar `Exception` genérica en
   vez de `rest_framework.exceptions.AuthenticationFailed` dentro del
   serializer de login, Django Test Client propagaba la excepción como un
   error no controlado (500) en vez de devolver un 401/400 normal. Se
   corrigió usando la excepción correcta de DRF.
2. **Selector de prueba ambiguo + interacción con el rate-limit real**: la
   prueba E2E de login usaba `text=Calificaciones tributarias`, que por
   coincidencia de subcadena (case-insensitive) también calzaba con el
   subtítulo de la propia pantalla de login ("Mantenedor de Calificaciones
   Tributarias"). Esto generaba falsos positivos de "login exitoso" cuando
   en realidad el login había sido rechazado por el límite de intentos por
   minuto (`ScopedRateThrottle` en `/api/auth/login/`) al correr la suite
   muchas veces seguidas en poco tiempo durante el desarrollo. Se corrigió
   el selector para apuntar al encabezado real de la página (`h2`) y se
   agregó `LOGIN_THROTTLE_RATE` como variable de entorno para poder relajar
   el límite solo en el entorno de pruebas, sin tocar el valor de
   producción (10/min).

Ambos casos confirman que el proceso de pruebas se tomó en serio: no se
ajustó el resultado para que "pasara", se investigó la causa raíz de cada
falla hasta identificarla con precisión.

## 4. Recomendaciones (criterio 3.1.6.13)

- Antes de un despliegue a producción, agregar un test de carga (Locust o
  similar) sobre el endpoint de carga CSV con archivos de miles de filas,
  ya que el protocolo actual solo valida corrección funcional, no volumen.
- Sumar pruebas de concurrencia: si dos usuarios editan la misma calificación
  al mismo tiempo, hoy gana el último `save()` sin aviso (no hay bloqueo
  optimista). Quedó fuera del alcance de esta unidad por tiempo, documentado
  como mejora futura.
- Migrar el throttling de login de memoria local (`AnonRateThrottle` por
  IP) a un backend compartido (Redis) si se despliega con más de un proceso
  worker, para que el límite de intentos sea consistente entre procesos.

## 5. Evidencias

Capturas de pantalla de la ejecución real (backend PostgreSQL + frontend
React, ambos corriendo localmente) en `docs/evidencias/`:
- `01_lista.png` — listado de calificaciones como Jefe de operaciones.
- `02_formulario.png` — formulario de nueva calificación.
- `03_lista_actualizada.png` — factores recalculados tras guardar.
- `06_auditoria_ok.png` — bitácora de auditoría con las acciones reales.
- `07_mobile_analista.png` — vista responsive en celular (390px) como Analista.

Salida completa de pytest (16/16 backend, 8/8 E2E) en `docs/evidencias/resultados_pytest.txt`.
