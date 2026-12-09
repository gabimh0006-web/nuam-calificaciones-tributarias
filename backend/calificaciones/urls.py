from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

router = DefaultRouter()
router.register("instrumentos", views.InstrumentoViewSet)
router.register("calificaciones", views.CalificacionViewSet)
router.register("usuarios", views.UsuarioViewSet)
router.register("auditoria", views.RegistroAuditoriaViewSet)

urlpatterns = [
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("calificaciones/carga-csv/", views.cargar_csv, name="cargar_csv"),
    path("usuarios/<int:pk>/desbloquear/", views.desbloquear_usuario, name="desbloquear_usuario"),
    path("", include(router.urls)),
]
