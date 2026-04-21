"""
Tests del módulo Scheduling.

Cubren:
- Creación de Profesional y Cita
- Validaciones de negocio: traslape, horario de sucursal, fin > inicio
- Scope del manager
- Endpoint de eventos y mover cita
"""
import json
from datetime import time, timezone as tz

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts.models import Rol, Usuario, UsuarioSucursal
from apps.clients.models import Cliente
from apps.core.models import Organizacion, Sucursal
from apps.scheduling.models import Cita, EstadoCita, Profesional


# ---------------------------------------------------------------------------
# Helpers y fixtures
# ---------------------------------------------------------------------------


def dt(year, month, day, hour, minute=0):
    """
    Crea un datetime timezone-aware en UTC para tests.
    Nota: America/Mexico_City es UTC-6, así que para caer dentro del horario
    de negocio (08:00-20:00 local) usamos horas UTC+6:
      16:00 UTC = 10:00 México   ← dentro de horario laboral
      06:00 UTC = 00:00 México   ← fuera de horario (madrugada)
    """
    return timezone.datetime(year, month, day, hour, minute, tzinfo=tz.utc)


@pytest.fixture
def org(db):
    return Organizacion.objects.create(nombre="Clínica Test", slug="clinica-test")


@pytest.fixture
def sucursal(org):
    return Sucursal.objects.create(
        organizacion=org,
        nombre="Norte",
        slug="norte",
        horario_apertura=time(8, 0),
        horario_cierre=time(20, 0),
    )


@pytest.fixture
def sucursal_sin_horario(org):
    return Sucursal.objects.create(organizacion=org, nombre="Sur", slug="sur")


@pytest.fixture
def usuario_base(org):
    return Usuario.objects.create_user(username="base", password="pass", organizacion=org)


@pytest.fixture
def profesional(usuario_base, sucursal):
    prof = Profesional.objects.create(usuario=usuario_base, especialidad="Odontología General")
    prof.sucursales.add(sucursal)
    return prof


@pytest.fixture
def cliente(org, sucursal):
    return Cliente.objects.create(
        organizacion=org, sucursal_origen=sucursal, nombre="Juan", apellidos="Pérez"
    )


def make_cita(org, sucursal, profesional, cliente, inicio, fin, estado=EstadoCita.PROGRAMADA):
    return Cita(
        organizacion=org,
        sucursal=sucursal,
        profesional=profesional,
        cliente=cliente,
        inicio=inicio,
        fin=fin,
        estado=estado,
    )


# ---------------------------------------------------------------------------
# Tests del modelo Profesional
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestProfesional:
    def test_crear_profesional(self, profesional, sucursal):
        assert profesional.pk is not None
        assert profesional.activo is True
        assert sucursal in profesional.sucursales.all()

    def test_str_con_especialidad(self, profesional, usuario_base):
        usuario_base.first_name = "Dra. Ana"
        usuario_base.last_name = "García"
        usuario_base.save()
        profesional.refresh_from_db()
        assert "García" in str(profesional)
        assert "Odontología" in str(profesional)


# ---------------------------------------------------------------------------
# Tests de validaciones de negocio en Cita
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestCitaValidaciones:
    def test_fin_menor_que_inicio_falla(self, org, sucursal, profesional, cliente):
        cita = make_cita(
            org, sucursal, profesional, cliente,
            inicio=dt(2025, 6, 1, 10),
            fin=dt(2025, 6, 1, 9),  # fin antes de inicio
        )
        with pytest.raises(ValidationError) as exc:
            cita.full_clean()
        assert "fin" in exc.value.message_dict

    def test_fin_igual_a_inicio_falla(self, org, sucursal, profesional, cliente):
        cita = make_cita(
            org, sucursal, profesional, cliente,
            inicio=dt(2025, 6, 1, 10),
            fin=dt(2025, 6, 1, 10),
        )
        with pytest.raises(ValidationError) as exc:
            cita.full_clean()
        assert "fin" in exc.value.message_dict

    def test_traslape_con_cita_activa_falla(self, org, sucursal, profesional, cliente):
        # 16:00-17:00 UTC = 10:00-11:00 México — dentro de horario laboral
        cita1 = make_cita(org, sucursal, profesional, cliente, dt(2025, 6, 1, 16), dt(2025, 6, 1, 17))
        cita1.save()

        # Nueva cita: 16:30-17:30 UTC (solapa)
        cita2 = make_cita(org, sucursal, profesional, cliente, dt(2025, 6, 1, 16, 30), dt(2025, 6, 1, 17, 30))
        with pytest.raises(ValidationError) as exc:
            cita2.full_clean()
        assert "inicio" in exc.value.message_dict

    def test_cita_cancelada_no_bloquea_traslape(self, org, sucursal, profesional, cliente):
        """Una cita cancelada no debe bloquear el horario del profesional."""
        # 16:00-17:00 UTC = 10:00-11:00 México
        cita1 = make_cita(
            org, sucursal, profesional, cliente,
            dt(2025, 6, 1, 16), dt(2025, 6, 1, 17),
            estado=EstadoCita.CANCELADA,
        )
        cita1.save()

        # Cita nueva en el mismo horario — debe ser válida
        cita2 = make_cita(org, sucursal, profesional, cliente, dt(2025, 6, 1, 16), dt(2025, 6, 1, 17))
        cita2.full_clean()  # no debe lanzar error
        cita2.save()
        assert cita2.pk is not None

    def test_citas_contiguas_no_solapan(self, org, sucursal, profesional, cliente):
        """16:00-17:00 y 17:00-18:00 UTC son contiguas, no solapadas."""
        cita1 = make_cita(org, sucursal, profesional, cliente, dt(2025, 6, 1, 16), dt(2025, 6, 1, 17))
        cita1.save()

        cita2 = make_cita(org, sucursal, profesional, cliente, dt(2025, 6, 1, 17), dt(2025, 6, 1, 18))
        cita2.full_clean()  # no debe lanzar error

    def test_fuera_de_horario_sucursal_falla(self, org, sucursal, profesional, cliente):
        """Sucursal abre 08:00-20:00 México. 06:00 UTC = 00:00 México → antes de apertura."""
        cita = make_cita(
            org, sucursal, profesional, cliente,
            inicio=dt(2025, 6, 1, 6),   # 06:00 UTC = 00:00 México (madrugada)
            fin=dt(2025, 6, 1, 7),
        )
        with pytest.raises(ValidationError) as exc:
            cita.full_clean()
        assert "inicio" in exc.value.message_dict

    def test_sin_horario_definido_no_valida_horario(
        self, org, sucursal_sin_horario, profesional, cliente
    ):
        """Si la sucursal no tiene horario definido, no se valida."""
        profesional.sucursales.add(sucursal_sin_horario)
        cita = make_cita(
            org, sucursal_sin_horario, profesional, cliente,
            inicio=dt(2025, 6, 1, 16),  # 10:00 México
            fin=dt(2025, 6, 1, 17),
        )
        # No debe lanzar error por horario (sucursal sin horario configurado)
        # Solo puede fallar si hay otro error
        try:
            cita.full_clean()
        except ValidationError as e:
            assert "inicio" not in e.message_dict

    def test_profesional_fuera_de_sucursal_falla(
        self, org, sucursal_sin_horario, profesional, cliente
    ):
        """El profesional no atiende en sucursal_sin_horario."""
        # profesional solo tiene 'sucursal' (Norte), no 'sucursal_sin_horario' (Sur)
        cita = make_cita(
            org, sucursal_sin_horario, profesional, cliente,
            inicio=dt(2025, 6, 1, 16), fin=dt(2025, 6, 1, 17),
        )
        with pytest.raises(ValidationError) as exc:
            cita.full_clean()
        assert "profesional" in exc.value.message_dict


# ---------------------------------------------------------------------------
# Tests del manager — scope
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestCitaManagerScope:
    def test_recepcionista_solo_ve_citas_de_su_sucursal(
        self, org, sucursal, sucursal_sin_horario, profesional, cliente
    ):
        recep = Usuario.objects.create_user(
            username="recep_sched", password="pass", organizacion=org
        )
        UsuarioSucursal.objects.create(usuario=recep, sucursal=sucursal, rol=Rol.RECEPCIONISTA)

        cita_norte = Cita.objects.create(
            organizacion=org, sucursal=sucursal, profesional=profesional,
            cliente=cliente, inicio=dt(2025, 6, 1, 16), fin=dt(2025, 6, 1, 17),
        )
        profesional.sucursales.add(sucursal_sin_horario)
        Cita.objects.create(
            organizacion=org, sucursal=sucursal_sin_horario, profesional=profesional,
            cliente=cliente, inicio=dt(2025, 6, 2, 16), fin=dt(2025, 6, 2, 17),
        )

        qs = Cita.objects.for_user(recep)
        assert cita_norte in qs
        assert qs.count() == 1

    def test_dueno_ve_citas_de_todas_las_sucursales(
        self, org, sucursal, sucursal_sin_horario, profesional, cliente
    ):
        dueno = Usuario.objects.create_user(username="dueno_sched", password="pass", organizacion=org)
        UsuarioSucursal.objects.create(usuario=dueno, sucursal=sucursal, rol=Rol.DUENO)

        profesional.sucursales.add(sucursal_sin_horario)
        Cita.objects.create(
            organizacion=org, sucursal=sucursal, profesional=profesional,
            cliente=cliente, inicio=dt(2025, 6, 1, 10), fin=dt(2025, 6, 1, 11),
        )
        Cita.objects.create(
            organizacion=org, sucursal=sucursal_sin_horario, profesional=profesional,
            cliente=cliente, inicio=dt(2025, 6, 2, 10), fin=dt(2025, 6, 2, 11),
        )
        assert Cita.objects.for_user(dueno).count() == 2


# ---------------------------------------------------------------------------
# Tests de vistas
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestCalendarioVistas:
    def test_calendario_requiere_login(self):
        from django.test import Client as DjangoClient
        c = DjangoClient()
        response = c.get("/agenda/")
        assert response.status_code == 302
        assert "login" in response["Location"]

    def test_eventos_api_devuelve_json(self, org, sucursal, profesional, cliente):
        from django.test import Client as DjangoClient

        dueno = Usuario.objects.create_user(username="dueno_api", password="pass", organizacion=org)
        UsuarioSucursal.objects.create(usuario=dueno, sucursal=sucursal, rol=Rol.DUENO)
        Cita.objects.create(
            organizacion=org, sucursal=sucursal, profesional=profesional,
            cliente=cliente, inicio=dt(2025, 6, 1, 10), fin=dt(2025, 6, 1, 11),
        )
        c = DjangoClient()
        c.force_login(dueno)
        response = c.get("/agenda/eventos/")
        assert response.status_code == 200
        data = json.loads(response.content)
        assert isinstance(data, list)
        assert len(data) == 1
        assert "start" in data[0]
        assert "end" in data[0]

    def test_calendario_global_deniega_a_recepcionista(self, org, sucursal):
        from django.test import Client as DjangoClient

        recep = Usuario.objects.create_user(username="recep_global", password="pass", organizacion=org)
        UsuarioSucursal.objects.create(usuario=recep, sucursal=sucursal, rol=Rol.RECEPCIONISTA)
        c = DjangoClient()
        c.force_login(recep)
        response = c.get("/agenda/global/")
        assert response.status_code == 403
