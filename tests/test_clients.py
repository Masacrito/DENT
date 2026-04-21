"""
Tests del módulo Clients.

Cubren:
- Creación y validación del modelo Cliente
- Scope del manager: cada rol ve solo lo que le corresponde
- Vistas CRUD: acceso, scope en queryset y HTMX
"""
import pytest
from django.test import RequestFactory

from apps.accounts.models import Rol, Usuario, UsuarioSucursal
from apps.clients.models import Cliente
from apps.common.middleware import OrganizacionScopeMiddleware
from apps.core.models import Organizacion, Sucursal


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def org(db):
    return Organizacion.objects.create(nombre="Clínica Test", slug="clinica-test")


@pytest.fixture
def sucursal_norte(org):
    return Sucursal.objects.create(organizacion=org, nombre="Norte", slug="norte")


@pytest.fixture
def sucursal_sur(org):
    return Sucursal.objects.create(organizacion=org, nombre="Sur", slug="sur")


@pytest.fixture
def org_b(db):
    return Organizacion.objects.create(nombre="Otra Clínica", slug="otra-clinica")


@pytest.fixture
def sucursal_b(org_b):
    return Sucursal.objects.create(organizacion=org_b, nombre="Única", slug="unica")


def make_user(username, org, sucursal, rol):
    user = Usuario.objects.create_user(username=username, password="pass", organizacion=org)
    UsuarioSucursal.objects.create(usuario=user, sucursal=sucursal, rol=rol)
    return user


def make_cliente(org, sucursal, nombre="Juan", apellidos="Pérez"):
    return Cliente.objects.create(
        organizacion=org,
        sucursal_origen=sucursal,
        nombre=nombre,
        apellidos=apellidos,
    )


# ---------------------------------------------------------------------------
# Tests del modelo
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestClienteModelo:
    def test_crear_cliente(self, org, sucursal_norte):
        cliente = make_cliente(org, sucursal_norte)
        assert cliente.pk is not None
        assert cliente.activo is True
        assert cliente.datos_extra == {}

    def test_str(self, org, sucursal_norte):
        cliente = Cliente(nombre="Ana", apellidos="García")
        assert str(cliente) == "García, Ana"

    def test_nombre_completo(self, org, sucursal_norte):
        cliente = Cliente(nombre="Ana", apellidos="García")
        assert cliente.nombre_completo == "Ana García"

    def test_ordenacion_por_apellidos(self, org, sucursal_norte):
        # Usamos apellidos ASCII para no depender del collation de la BD en tests
        make_cliente(org, sucursal_norte, nombre="Zoe", apellidos="Zapata")
        make_cliente(org, sucursal_norte, nombre="Ana", apellidos="Aranda")
        primero = Cliente.objects.first()
        assert primero.apellidos == "Aranda"


# ---------------------------------------------------------------------------
# Tests del manager — scope de acceso
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestClienteManagerScope:
    def test_recepcionista_solo_ve_clientes_de_su_sucursal(
        self, org, sucursal_norte, sucursal_sur
    ):
        user = make_user("recep", org, sucursal_norte, Rol.RECEPCIONISTA)
        cliente_norte = make_cliente(org, sucursal_norte, apellidos="Norte")
        make_cliente(org, sucursal_sur, apellidos="Sur")

        qs = Cliente.objects.for_user(user)
        assert cliente_norte in qs
        assert qs.count() == 1

    def test_dueno_ve_todos_los_clientes_de_su_org(
        self, org, sucursal_norte, sucursal_sur
    ):
        user = make_user("dueno", org, sucursal_norte, Rol.DUENO)
        make_cliente(org, sucursal_norte, apellidos="Norte")
        make_cliente(org, sucursal_sur, apellidos="Sur")

        assert Cliente.objects.for_user(user).count() == 2

    def test_usuario_org_b_no_ve_clientes_de_org_a(
        self, org, sucursal_norte, org_b, sucursal_b
    ):
        make_cliente(org, sucursal_norte, apellidos="OrgA")
        user_b = make_user("user_b", org_b, sucursal_b, Rol.RECEPCIONISTA)
        make_cliente(org_b, sucursal_b, apellidos="OrgB")

        qs = Cliente.objects.for_user(user_b)
        assert qs.count() == 1
        assert qs.first().apellidos == "OrgB"

    def test_superuser_ve_todos(self, org, sucursal_norte, org_b, sucursal_b):
        make_cliente(org, sucursal_norte, apellidos="OrgA")
        make_cliente(org_b, sucursal_b, apellidos="OrgB")
        superuser = Usuario.objects.create_superuser(username="god", password="pass")

        assert Cliente.objects.for_user(superuser).count() == 2


# ---------------------------------------------------------------------------
# Tests de vistas
# ---------------------------------------------------------------------------


@pytest.fixture
def client_django(db):
    from django.test import Client as DjangoClient
    return DjangoClient()


@pytest.mark.django_db
class TestClienteVistas:
    def test_lista_requiere_login(self, client_django):
        response = client_django.get("/clientes/")
        assert response.status_code == 302
        assert "login" in response["Location"]

    def test_lista_muestra_solo_clientes_del_usuario(
        self, client_django, org, sucursal_norte, sucursal_sur
    ):
        user = make_user("recep_vista", org, sucursal_norte, Rol.RECEPCIONISTA)
        make_cliente(org, sucursal_norte, apellidos="Visible")
        make_cliente(org, sucursal_sur, apellidos="Oculto")

        client_django.force_login(user)
        response = client_django.get("/clientes/")

        assert response.status_code == 200
        assert "Visible" in response.content.decode()
        assert "Oculto" not in response.content.decode()

    def test_busqueda_htmx_devuelve_partial(self, client_django, org, sucursal_norte):
        user = make_user("recep_htmx", org, sucursal_norte, Rol.RECEPCIONISTA)
        make_cliente(org, sucursal_norte, nombre="Carlos", apellidos="Ramírez")

        client_django.force_login(user)
        response = client_django.get(
            "/clientes/?q=Carlos",
            HTTP_HX_REQUEST="true",
        )
        assert response.status_code == 200
        # El partial no contiene el bloque de navegación completo
        content = response.content.decode()
        assert "Ramírez" in content
        assert "<!DOCTYPE html>" not in content

    def test_detalle_scope_impide_ver_cliente_ajeno(
        self, client_django, org, sucursal_norte, org_b, sucursal_b
    ):
        user_b = make_user("user_b_vista", org_b, sucursal_b, Rol.RECEPCIONISTA)
        cliente_a = make_cliente(org, sucursal_norte, apellidos="Ajeno")

        client_django.force_login(user_b)
        response = client_django.get(f"/clientes/{cliente_a.pk}/")
        assert response.status_code == 404
