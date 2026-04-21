import pytest
from django.db import IntegrityError

from apps.core.models import Organizacion, Sucursal


@pytest.mark.django_db
class TestOrganizacion:
    def test_crear_organizacion(self):
        org = Organizacion.objects.create(nombre="Clínica Ejemplo", slug="clinica-ejemplo")
        assert org.pk is not None
        assert org.activa is True

    def test_slug_auto_generado_en_save(self):
        org = Organizacion(nombre="Clínica Los Pinos")
        org.save()
        assert org.slug == "clinica-los-pinos"

    def test_slug_no_se_sobreescribe_si_ya_existe(self):
        org = Organizacion(nombre="Dental Express", slug="mi-slug-custom")
        org.save()
        assert org.slug == "mi-slug-custom"

    def test_str(self):
        org = Organizacion(nombre="Dental Express")
        assert str(org) == "Dental Express"

    def test_slug_unico(self):
        Organizacion.objects.create(nombre="Red A", slug="red-a")
        with pytest.raises(IntegrityError):
            Organizacion.objects.create(nombre="Red B", slug="red-a")


@pytest.mark.django_db
class TestSucursal:
    def test_crear_sucursal(self):
        org = Organizacion.objects.create(nombre="Red Dental", slug="red-dental")
        sucursal = Sucursal.objects.create(organizacion=org, nombre="Sucursal Norte", slug="norte")
        assert sucursal.pk is not None
        assert sucursal.activa is True
        assert sucursal.organizacion == org

    def test_str(self):
        org = Organizacion(nombre="Red Dental", slug="red-dental")
        sucursal = Sucursal(organizacion=org, nombre="Norte")
        assert str(sucursal) == "Red Dental — Norte"

    def test_mismo_slug_en_distinta_organizacion_es_valido(self):
        org1 = Organizacion.objects.create(nombre="Org A", slug="org-a")
        org2 = Organizacion.objects.create(nombre="Org B", slug="org-b")
        Sucursal.objects.create(organizacion=org1, nombre="Centro", slug="centro")
        # El mismo slug en otra organización es válido
        s2 = Sucursal.objects.create(organizacion=org2, nombre="Centro", slug="centro")
        assert s2.pk is not None

    def test_slug_duplicado_en_misma_organizacion_falla(self):
        org = Organizacion.objects.create(nombre="Org A", slug="org-a")
        Sucursal.objects.create(organizacion=org, nombre="Centro", slug="centro")
        with pytest.raises(IntegrityError):
            Sucursal.objects.create(organizacion=org, nombre="Centro 2", slug="centro")

    def test_slug_auto_generado(self):
        org = Organizacion.objects.create(nombre="Org X", slug="org-x")
        sucursal = Sucursal(organizacion=org, nombre="Sucursal Sur")
        sucursal.save()
        assert sucursal.slug == "sucursal-sur"
