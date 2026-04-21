import pytest
from django.db import IntegrityError

from apps.accounts.models import Rol, Usuario, UsuarioSucursal
from apps.core.models import Organizacion, Sucursal


@pytest.fixture
def organizacion(db):
    return Organizacion.objects.create(nombre="Red Dental", slug="red-dental")


@pytest.fixture
def sucursal(organizacion):
    return Sucursal.objects.create(organizacion=organizacion, nombre="Sucursal Norte", slug="norte")


@pytest.fixture
def sucursal_sur(organizacion):
    return Sucursal.objects.create(organizacion=organizacion, nombre="Sucursal Sur", slug="sur")


@pytest.mark.django_db
class TestUsuario:
    def test_crear_usuario(self, organizacion):
        user = Usuario.objects.create_user(
            username="dr_garcia", password="pass123", organizacion=organizacion
        )
        assert user.pk is not None
        assert user.organizacion == organizacion
        assert user.check_password("pass123")

    def test_str_con_nombre_completo(self, organizacion):
        user = Usuario(username="jperez", first_name="Juan", last_name="Pérez")
        assert str(user) == "Juan Pérez"

    def test_str_sin_nombre_usa_username(self):
        user = Usuario(username="jperez")
        assert str(user) == "jperez"

    def test_superuser_sin_organizacion(self):
        user = Usuario.objects.create_superuser(username="admin", password="admin123")
        assert user.is_superuser is True
        assert user.is_staff is True
        assert user.organizacion is None

    def test_usuario_inactivo_por_defecto_no(self, organizacion):
        user = Usuario.objects.create_user(username="dr_ramos", password="x", organizacion=organizacion)
        assert user.is_active is True


@pytest.mark.django_db
class TestUsuarioSucursal:
    def test_asignar_rol_a_sucursal(self, organizacion, sucursal):
        user = Usuario.objects.create_user(
            username="recep", password="pass", organizacion=organizacion
        )
        asignacion = UsuarioSucursal.objects.create(
            usuario=user, sucursal=sucursal, rol=Rol.RECEPCIONISTA
        )
        assert asignacion.rol == Rol.RECEPCIONISTA
        assert asignacion.get_rol_display() == "Recepcionista"

    def test_usuario_puede_tener_roles_en_distintas_sucursales(self, organizacion, sucursal, sucursal_sur):
        """Un usuario puede ser recepcionista en Norte y operativo en Sur."""
        user = Usuario.objects.create_user(
            username="polivalente", password="pass", organizacion=organizacion
        )
        UsuarioSucursal.objects.create(usuario=user, sucursal=sucursal, rol=Rol.RECEPCIONISTA)
        UsuarioSucursal.objects.create(usuario=user, sucursal=sucursal_sur, rol=Rol.OPERATIVO)
        assert user.usuario_sucursales.count() == 2

    def test_un_usuario_un_rol_por_sucursal(self, organizacion, sucursal):
        """Un usuario no puede tener dos filas para la misma sucursal."""
        user = Usuario.objects.create_user(
            username="recep2", password="pass", organizacion=organizacion
        )
        UsuarioSucursal.objects.create(usuario=user, sucursal=sucursal, rol=Rol.RECEPCIONISTA)
        with pytest.raises(IntegrityError):
            UsuarioSucursal.objects.create(usuario=user, sucursal=sucursal, rol=Rol.OPERATIVO)

    def test_str(self, organizacion, sucursal):
        user = Usuario.objects.create_user(
            username="dr_vidal", password="pass", organizacion=organizacion
        )
        asignacion = UsuarioSucursal(usuario=user, sucursal=sucursal, rol=Rol.ADMIN_SUCURSAL)
        assert "dr_vidal" in str(asignacion)
        assert "Admin Sucursal" in str(asignacion)
