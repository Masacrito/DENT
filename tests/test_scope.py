"""
Tests de aislamiento de scope por sucursal y organización.

Validan que el middleware y el manager nunca mezclen datos entre organizaciones,
y que cada rol vea solo lo que le corresponde.
"""
import pytest
from django.test import RequestFactory

from apps.accounts.models import Rol, Usuario, UsuarioSucursal
from apps.common.middleware import OrganizacionScopeMiddleware
from apps.core.models import Organizacion, Sucursal


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def org_a(db):
    return Organizacion.objects.create(nombre="Clínica A", slug="clinica-a")


@pytest.fixture
def org_b(db):
    return Organizacion.objects.create(nombre="Clínica B", slug="clinica-b")


@pytest.fixture
def sucursal_a1(org_a):
    return Sucursal.objects.create(organizacion=org_a, nombre="Norte", slug="norte")


@pytest.fixture
def sucursal_a2(org_a):
    return Sucursal.objects.create(organizacion=org_a, nombre="Sur", slug="sur")


@pytest.fixture
def sucursal_b1(org_b):
    return Sucursal.objects.create(organizacion=org_b, nombre="Centro B", slug="centro-b")


@pytest.fixture
def usuario_recepcionista(org_a, sucursal_a1):
    """Usuario de Org A asignado SOLO a sucursal A1 como recepcionista."""
    user = Usuario.objects.create_user(
        username="recep_norte", password="pass", organizacion=org_a
    )
    UsuarioSucursal.objects.create(usuario=user, sucursal=sucursal_a1, rol=Rol.RECEPCIONISTA)
    return user


@pytest.fixture
def usuario_dueno(org_a, sucursal_a1, sucursal_a2):
    """Usuario dueño de Org A — debe ver todas las sucursales de su org."""
    user = Usuario.objects.create_user(
        username="dueno_a", password="pass", organizacion=org_a
    )
    UsuarioSucursal.objects.create(usuario=user, sucursal=sucursal_a1, rol=Rol.DUENO)
    return user


@pytest.fixture
def usuario_org_b(org_b, sucursal_b1):
    """Usuario de Org B asignado a sucursal B1."""
    user = Usuario.objects.create_user(
        username="recep_b", password="pass", organizacion=org_b
    )
    UsuarioSucursal.objects.create(usuario=user, sucursal=sucursal_b1, rol=Rol.RECEPCIONISTA)
    return user


@pytest.fixture
def middleware():
    return OrganizacionScopeMiddleware(get_response=lambda r: r)


@pytest.fixture
def rf():
    return RequestFactory()


def apply_middleware(middleware, rf, user):
    request = rf.get("/")
    request.user = user
    middleware(request)
    return request


# ---------------------------------------------------------------------------
# Tests de middleware — sucursales_visibles
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestOrganizacionScopeMiddleware:
    def test_anonimo_no_tiene_scope(self, middleware, rf):
        from django.contrib.auth.models import AnonymousUser

        request = rf.get("/")
        request.user = AnonymousUser()
        middleware(request)

        assert request.organizacion is None
        assert request.sucursales_visibles.count() == 0

    def test_recepcionista_solo_ve_su_sucursal(
        self, middleware, rf, usuario_recepcionista, sucursal_a1, sucursal_a2, sucursal_b1
    ):
        request = apply_middleware(middleware, rf, usuario_recepcionista)

        ids_visibles = set(request.sucursales_visibles.values_list("id", flat=True))
        assert sucursal_a1.id in ids_visibles
        assert sucursal_a2.id not in ids_visibles  # no está asignado a A2
        assert sucursal_b1.id not in ids_visibles  # es de otra organización

    def test_dueno_ve_todas_las_sucursales_de_su_org(
        self, middleware, rf, usuario_dueno, sucursal_a1, sucursal_a2, sucursal_b1
    ):
        request = apply_middleware(middleware, rf, usuario_dueno)

        ids_visibles = set(request.sucursales_visibles.values_list("id", flat=True))
        assert sucursal_a1.id in ids_visibles
        assert sucursal_a2.id in ids_visibles   # dueño ve toda la org
        assert sucursal_b1.id not in ids_visibles  # pero no otras orgs

    def test_usuario_org_b_no_ve_sucursales_de_org_a(
        self, middleware, rf, usuario_org_b, sucursal_a1, sucursal_a2, sucursal_b1
    ):
        request = apply_middleware(middleware, rf, usuario_org_b)

        ids_visibles = set(request.sucursales_visibles.values_list("id", flat=True))
        assert sucursal_b1.id in ids_visibles
        assert sucursal_a1.id not in ids_visibles
        assert sucursal_a2.id not in ids_visibles

    def test_superuser_ve_todo(self, middleware, rf, sucursal_a1, sucursal_a2, sucursal_b1):
        superuser = Usuario.objects.create_superuser(username="god", password="pass")
        request = apply_middleware(middleware, rf, superuser)

        ids_visibles = set(request.sucursales_visibles.values_list("id", flat=True))
        assert sucursal_a1.id in ids_visibles
        assert sucursal_a2.id in ids_visibles
        assert sucursal_b1.id in ids_visibles

    def test_middleware_inyecta_organizacion(self, middleware, rf, usuario_recepcionista, org_a):
        request = apply_middleware(middleware, rf, usuario_recepcionista)
        assert request.organizacion == org_a


# ---------------------------------------------------------------------------
# Tests del decorador @rol_requerido
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestRolRequerido:
    def _get_view_with_rol(self, *roles):
        from django.http import HttpResponse

        from apps.common.decorators import rol_requerido

        @rol_requerido(*roles)
        def vista_protegida(request):
            return HttpResponse("OK")

        return vista_protegida

    def test_usuario_con_rol_correcto_accede(self, rf, middleware, usuario_recepcionista):
        request = apply_middleware(middleware, rf, usuario_recepcionista)
        vista = self._get_view_with_rol("RECEPCIONISTA")
        response = vista(request)
        assert response.status_code == 200

    def test_usuario_sin_rol_requerido_obtiene_403(self, rf, middleware, usuario_recepcionista):
        from django.core.exceptions import PermissionDenied

        request = apply_middleware(middleware, rf, usuario_recepcionista)
        vista = self._get_view_with_rol("DUENO")
        with pytest.raises(PermissionDenied):
            vista(request)

    def test_superuser_siempre_accede(self, rf, middleware):
        superuser = Usuario.objects.create_superuser(username="super2", password="pass")
        request = apply_middleware(middleware, rf, superuser)
        vista = self._get_view_with_rol("DUENO")
        response = vista(request)
        assert response.status_code == 200

    def test_anonimo_es_redirigido_a_login(self, rf):
        from django.contrib.auth.models import AnonymousUser

        request = rf.get("/vista-protegida/")
        request.user = AnonymousUser()
        vista = self._get_view_with_rol("DUENO")
        response = vista(request)
        assert response.status_code == 302
        assert "login" in response["Location"]
