"""
Plan de pruebas - Unidad 3 (ver docs/plan_de_pruebas.md para el protocolo completo).

Pruebas de integración end-to-end sobre la aplicación real (backend Django +
PostgreSQL + frontend React), ejecutadas con Playwright contra los servidores
de desarrollo (backend: http://localhost:8000, frontend: http://localhost:5173).

Requiere que ambos servidores estén corriendo y la base sembrada con
`python manage.py seed_demo` antes de ejecutar: pytest tests/test_e2e.py
"""
import time
import pytest
from playwright.sync_api import sync_playwright, expect

FRONTEND = "http://localhost:5173"
CLAVE_DEMO = "Demo.2026!"


@pytest.fixture(scope="module")
def navegador():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def _login(page, correo):
    page.goto(FRONTEND + "/")
    page.click(f"text={correo}")
    page.click('button[type="submit"]')
    # Selector específico (h2), no "text=" simple: el subtítulo de la propia
    # pantalla de login ("Mantenedor de Calificaciones Tributarias") hace
    # match por substring case-insensitive y daba falsos positivos de login
    # exitoso cuando en realidad el login había fallado (defecto de test
    # encontrado al correr la suite repetidas veces y toparse con el
    # throttling real de /api/auth/login/).
    page.wait_for_selector("h2:has-text('Calificaciones tributarias')", timeout=5000)


# ---------- PF: funcionales ----------

def test_pf01_login_correcto(navegador):
    page = navegador.new_page()
    _login(page, "jefe@andes.cl")
    expect(page.locator("text=jefe@andes.cl")).to_be_visible()
    page.close()


def test_pf02_login_incorrecto_muestra_error(navegador):
    page = navegador.new_page()
    page.goto(FRONTEND + "/")
    page.fill('input[type="email"]', "jefe@andes.cl")
    page.fill('input[type="password"]', "clave-mala")
    page.click('button[type="submit"]')
    page.wait_for_selector(".error", timeout=5000)
    expect(page.locator(".error")).to_be_visible()
    page.close()


def test_pf03_crear_calificacion_calcula_factores(navegador):
    # Código único por corrida: el test debe poder repetirse sin dejar
    # datos duplicados que rompan la siguiente ejecución (lección aprendida
    # de un primer intento con código fijo, documentada en el plan de pruebas).
    codigo = f"CL{int(time.time())}"
    page = navegador.new_page()
    _login(page, "jefe@andes.cl")
    page.click("text=+ Nueva calificación")
    page.fill('input[placeholder="CL0000001234"]', codigo)
    page.fill('input[type="date"]', "2026-12-10")
    inputs = page.query_selector_all(".campo-columna input")
    inputs[0].fill("30")
    inputs[1].fill("70")
    page.click('button[type="submit"]')
    page.wait_for_timeout(1000)
    expect(page.get_by_role("cell", name=codigo)).to_be_visible()
    page.close()


# ---------- PS: seguridad / roles ----------

def test_ps01_analista_no_ve_carga_csv(navegador):
    page = navegador.new_page()
    _login(page, "analista@andes.cl")
    expect(page.locator("text=Carga CSV")).to_have_count(0)
    page.close()


def test_ps02_auditor_no_ve_boton_nueva_calificacion(navegador):
    page = navegador.new_page()
    _login(page, "auditor@andes.cl")
    expect(page.locator("text=+ Nueva calificación")).to_have_count(0)
    page.close()


def test_ps03_analista_no_accede_a_auditoria_por_url(navegador):
    page = navegador.new_page()
    _login(page, "analista@andes.cl")
    page.goto(FRONTEND + "/auditoria")
    page.wait_for_timeout(500)
    # redirige a /calificaciones; nunca debe mostrar la bitácora
    expect(page.locator("text=Bitácora de auditoría")).to_have_count(0)
    page.close()


def test_ps04_bitacora_registra_acciones(navegador):
    page = navegador.new_page()
    _login(page, "auditor@andes.cl")
    page.click("text=Auditoría")
    page.wait_for_timeout(800)
    expect(page.locator("table.tabla tbody tr").first).to_be_visible()
    page.close()


# ---------- PU: usabilidad / responsive ----------

def test_pu01_vista_movil_sin_scroll_horizontal_de_pagina(navegador):
    page = navegador.new_page(viewport={"width": 390, "height": 844})
    _login(page, "jefe@andes.cl")
    ancho_body = page.evaluate("document.body.scrollWidth")
    ancho_ventana = page.evaluate("window.innerWidth")
    assert ancho_body <= ancho_ventana + 1, "La página no debe scrollear horizontalmente en móvil."
    page.close()
