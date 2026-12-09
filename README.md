# Mantenedor de Calificaciones Tributarias — nuam

Proyecto Integrado (TIHV43), Unidad 3 — Implementación de la solución.
INACAP Renca · Gabriel Alejandro Muñoz Hernández · trabajo individual.

Continúa el diseño de la Unidad 2 (arquitectura 4+1, modelo de datos,
seguridad, prototipo) con una implementación real: backend Django + API
REST, frontend React, base de datos PostgreSQL, autenticación JWT con
control de roles, carga masiva por CSV, auditoría y pruebas automatizadas.

## Declaración de uso de IA

Este proyecto se desarrolló con apoyo de IA (Claude, Anthropic), autorizado
por el docente Javier Ignacio Miles Avello. La IA generó el andamiaje del
backend (modelos, serializers, vistas, permisos), el frontend React y los
tests automatizados, bajo supervisión directa: cada endpoint se probó contra
una base PostgreSQL real antes de darlo por válido, se encontraron y
corrigieron defectos reales durante el proceso (ver
`docs/plan_de_pruebas.md`), y las pruebas manuales (navegación, roles,
responsive) se ejecutaron y revisaron personalmente. La implementación del
negocio real en producción (si nuam lo adopta) la escribe y mantiene
Gabriel Muñoz.

## Arquitectura

```
backend/   Django 6.1 + DRF + SimpleJWT + PostgreSQL
frontend/  React 19 + Vite + React Router
docs/      Plan de pruebas, evidencias, diagramas
tests/     Pruebas E2E (Playwright) sobre la app real
```

## Cómo levantar el proyecto

### Opción A — Con Docker (recomendado, más cercano a producción)

```bash
cp backend/.env.example backend/.env   # ajustar valores si se requiere
docker compose up --build
```

Esto levanta PostgreSQL, corre las migraciones, siembra los usuarios de
demostración y expone el backend en `http://localhost:8000`. Para el
frontend en desarrollo:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

### Opción B — Local sin Docker (lo usado durante el desarrollo)

Requiere PostgreSQL 16 instalado localmente.

```bash
# Backend
cd backend
python -m venv venv && source venv/bin/activate     # opcional pero recomendado
pip install -r requirements.txt
cp .env.example .env                                # editar DB_* según tu Postgres local
python manage.py migrate
python manage.py seed_demo
python manage.py runserver

# Frontend (en otra terminal)
cd frontend
cp .env.example .env
npm install
npm run dev
```

Frontend: `http://localhost:5173` · Backend: `http://localhost:8000/api`

## Usuarios de demostración

Contraseña para todos: `Demo.2026!`

| Correo | Rol | Puede |
|---|---|---|
| `jefe@andes.cl` | Jefe de operaciones | Todo: ver, crear, editar, eliminar, carga masiva CSV |
| `analista@andes.cl` | Analista tributario | Ver, crear, editar, eliminar (sin carga masiva) |
| `auditor@andes.cl` | Auditor de cumplimiento | Solo lectura + bitácora de auditoría |
| `admin@andes.cl` | Administrador nuam | Gestión de usuarios + bitácora (sin editar calificaciones) |

## Correr las pruebas

```bash
# Unitarias + integración de API (backend)
cd backend && python -m pytest -v

# End-to-end (requiere backend y frontend corriendo)
cd .. && python -m pytest tests/test_e2e.py -v
```

Ver `docs/plan_de_pruebas.md` para el protocolo completo, resultados
obtenidos vs. esperados, y evidencias en `docs/evidencias/`.

## Seguridad implementada

- Hash de contraseñas con Argon2id.
- Autenticación JWT (access de 15 min, refresh de 8 h, rotación de refresh).
- Bloqueo de cuenta tras 5 intentos fallidos (NIST SP 800-63B).
- Límite de tasa (`throttling`) sobre el endpoint de login.
- Permisos por rol (RBAC) aplicados en cada endpoint, no solo en la interfaz.
- CORS restringido a los orígenes conocidos del frontend (nunca `*`).
- Secretos y credenciales de base de datos fuera del código (variables de
  entorno vía `.env`, nunca versionado — ver `.gitignore`).
- Bitácora de auditoría de toda acción relevante (login, creación, edición,
  eliminación, carga masiva), con usuario y detalle.

## Regla de negocio central

Cada instrumento financiero tiene montos en las columnas 8 a 19. El factor
de cada columna es `monto_columna / suma(montos 8-19)`, con 8 decimales
exactos, y la suma de todos los factores de un instrumento no puede superar
1. El cálculo corrige un defecto real encontrado durante las pruebas de la
Unidad 2 (ver `calificaciones/services.py`): redondear cada factor por
separado puede hacer que la suma exceda 1 por un error de redondeo
acumulado; se corrige ajustando la diferencia sobre el factor más grande.
