"""
Capa de servicio para el dashboard.
Todas las funciones reciben un User y devuelven datos puros (dict / list).
No acceden a request; eso queda en la vista.
"""
from __future__ import annotations
from apps.scheduling.models import EstadoCita
from apps.scheduling.models import Profesional
from datetime import date, timedelta

from django.db.models import Count
from django.db.models.functions import ExtractHour
from django.utils import timezone as dj_tz

from apps.scheduling.models import Cita


# ─────────────────────────────────────────────
#  Helpers internos
# ─────────────────────────────────────────────

def _hoy_rango():
    """Devuelve (inicio, fin) aware para el día de hoy en la zona local."""
    ahora = dj_tz.localtime(dj_tz.now())
    inicio = ahora.replace(hour=0, minute=0, second=0, microsecond=0)
    fin = inicio + timedelta(days=1)
    return inicio, fin


def _semana_rango():
    """Lunes–domingo de la semana actual."""
    hoy = dj_tz.localtime(dj_tz.now()).date()
    lunes = hoy - timedelta(days=hoy.weekday())
    inicio = dj_tz.make_aware(
        dj_tz.datetime(lunes.year, lunes.month, lunes.day)
    )
    fin = inicio + timedelta(days=7)
    return inicio, fin


# ─────────────────────────────────────────────
#  Métricas individuales
# ─────────────────────────────────────────────

def citas_hoy_por_sucursal(user) -> list[dict]:
    """
    Citas de hoy agrupadas por sucursal.
    Devuelve: [{"sucursal": "Nombre", "total": N}, ...]
    """
    inicio, fin = _hoy_rango()
    qs = (
        Cita.objects.for_user(user)
        .filter(inicio__gte=inicio, inicio__lt=fin)
        .values("sucursal__nombre")
        .annotate(total=Count("pk"))
        .order_by("sucursal__nombre")
    )
    return [{"sucursal": r["sucursal__nombre"], "total": r["total"]} for r in qs]


def distribucion_estados_semana(user) -> list[dict]:
    inicio, fin = _semana_rango()
    qs = (
        Cita.objects.for_user(user)
        .filter(inicio__gte=inicio, inicio__lt=fin)
        .values("estado")
        .annotate(total=Count("pk"))
        .order_by("estado")
    )

    estado_labels = dict(EstadoCita.choices)

    return [
        {
            "estado": r["estado"],
            "label": estado_labels.get(r["estado"], r["estado"]),
            "total": r["total"],
        }
        for r in qs
    ]


def evolucion_citas_14_dias(user) -> list[dict]:
    """
    Número de citas por día en los últimos 14 días.
    Devuelve: [{"fecha": "2025-06-01", "total": N}, ...]
    Incluye días con 0 citas.
    """
    hoy = dj_tz.localtime(dj_tz.now()).date()
    inicio_date = hoy - timedelta(days=13)
    inicio_dt = dj_tz.make_aware(
        dj_tz.datetime(inicio_date.year, inicio_date.month, inicio_date.day)
    )
    fin_dt = (
        dj_tz.make_aware(dj_tz.datetime(hoy.year, hoy.month, hoy.day))
        + timedelta(days=1)
    )

    # Agrupamos en Python para evitar el bug de Django 5.2 con transforms en values()
    rows = list(
        Cita.objects.for_user(user)
        .filter(inicio__gte=inicio_dt, inicio__lt=fin_dt)
        .values_list("inicio", flat=True)
    )
    totales: dict = {}
    for dt_cita in rows:
        dia = dj_tz.localtime(dt_cita).date()
        totales[dia] = totales.get(dia, 0) + 1

    return [
        {"fecha": (inicio_date + timedelta(days=i)).isoformat(),
         "total": totales.get(inicio_date + timedelta(days=i), 0)}
        for i in range(14)
    ]

def nuevos_pacientes_semana(user) -> int:
    """Clientes creados esta semana dentro del scope del usuario."""
    from apps.clients.models import Cliente
    inicio, fin = _semana_rango()
    return (
        Cliente.objects.for_user(user)
        .filter(creado_en__gte=inicio, creado_en__lt=fin)
        .count()
    )


def top_profesionales_mes(user, top: int = 5) -> list[dict]:
    """
    Top N profesionales con más citas este mes.
    Devuelve: [{"profesional": "Nombre Apellido", "total": N}, ...]
    """
    ahora = dj_tz.localtime(dj_tz.now())
    inicio = ahora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    # Primer día del mes siguiente
    if inicio.month == 12:
        fin = inicio.replace(year=inicio.year + 1, month=1)
    else:
        fin = inicio.replace(month=inicio.month + 1)

    qs = (
        Cita.objects.for_user(user)
        .filter(inicio__gte=inicio, inicio__lt=fin)
        .exclude(profesional__isnull=True)
        .values("profesional")
        .annotate(total=Count("pk"))
        .order_by("-total")[:top]
    )

    prof_ids = [r["profesional"] for r in qs]

    profesionales = {
        p.id: p for p in Profesional.objects.select_related("usuario").filter(id__in=prof_ids)
    }

    return [
        {
            "profesional": str(profesionales[r["profesional"]]),
            "total": r["total"],
        }
        for r in qs
    ]

def citas_por_hora_semana(user) -> list[dict]:
    """
    Citas de la semana agrupadas por hora de inicio (franjas 7–21).
    Devuelve: [{"hora": 8, "label": "08:00", "total": N}, ...]
    """
    inicio, fin = _semana_rango()
    qs = (
        Cita.objects.for_user(user)
        .filter(inicio__gte=inicio, inicio__lt=fin)
        .values(hora=ExtractHour("inicio"))
        .annotate(total=Count("pk"))
        .order_by("hora")
    )
    totales = {r["hora"]: r["total"] for r in qs}
    return [
        {"hora": h, "label": f"{h:02d}:00", "total": totales.get(h, 0)}
        for h in range(7, 22)
    ]


def evolucion_por_estado_14_dias(user) -> dict:
    """
    Evolución diaria de citas COMPLETADA y CANCELADA en los últimos 14 días.
    Devuelve: {"fechas": [...], "completadas": [...], "canceladas": [...]}
    """
    hoy = dj_tz.localtime(dj_tz.now()).date()
    inicio_date = hoy - timedelta(days=13)
    inicio_dt = dj_tz.make_aware(
        dj_tz.datetime(inicio_date.year, inicio_date.month, inicio_date.day)
    )
    fin_dt = (
        dj_tz.make_aware(dj_tz.datetime(hoy.year, hoy.month, hoy.day))
        + timedelta(days=1)
    )

    # Agrupamos en Python para evitar el bug de Django 5.2 con transforms en values()
    rows = list(
        Cita.objects.for_user(user)
        .filter(inicio__gte=inicio_dt, inicio__lt=fin_dt, estado__in=["COMPLETADA", "CANCELADA"])
        .values_list("inicio", "estado")
    )
    por_dia: dict[tuple, int] = {}
    for dt_cita, estado in rows:
        key = (dj_tz.localtime(dt_cita).date(), estado)
        por_dia[key] = por_dia.get(key, 0) + 1

    fechas, completadas, canceladas = [], [], []
    for i in range(14):
        dia = inicio_date + timedelta(days=i)
        fechas.append(f"{dia.day:02d}/{dia.month:02d}")
        completadas.append(por_dia.get((dia, "COMPLETADA"), 0))
        canceladas.append(por_dia.get((dia, "CANCELADA"), 0))

    return {"fechas": fechas, "completadas": completadas, "canceladas": canceladas}


# ─────────────────────────────────────────────
#  Agregador
# ─────────────────────────────────────────────

def dashboard_data(user) -> dict:
    """Devuelve todas las métricas del dashboard en un solo dict."""
    return {
        "citas_hoy": citas_hoy_por_sucursal(user),
        "estados_semana": distribucion_estados_semana(user),
        "evolucion_14d": evolucion_citas_14_dias(user),
        "nuevos_pacientes": nuevos_pacientes_semana(user),
        "top_profesionales": top_profesionales_mes(user),
        "citas_por_hora": citas_por_hora_semana(user),
        "evolucion_estados": evolucion_por_estado_14_dias(user),
    }
