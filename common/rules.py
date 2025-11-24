from __future__ import annotations

from typing import Union

from .schemas import RawEvent, ProcessedAlert

# Umbrales (ajústalos si tu docente especifica otros)
TEMPERATURA_WARN = 35.0
TEMPERATURA_CRIT = 45.0

HUMO_WARN = 20.0
HUMO_CRIT = 50.0

VIBRACION_WARN = 3.0
VIBRACION_CRIT = 7.0


def _nivel_to_color(nivel: str) -> str:
    # Mapea niveles lógicos a colores solicitados
    if nivel == "critico":
        return "rojo"
    if nivel == "advertencia":
        return "amarillo"
    return "verde"


def _num(val: Union[str, int, float, bool]) -> float:
    if isinstance(val, bool):
        return 1.0 if val else 0.0
    if isinstance(val, (int, float)):
        return float(val)
    try:
        return float(str(val).replace(",", "."))
    except Exception:
        return float("nan")


def _mk_alert(nivel_logico: str, alerta: str, mensaje: str, e: RawEvent) -> ProcessedAlert:
    return ProcessedAlert(
        alerta=alerta,
        nivel=_nivel_to_color(nivel_logico),
        mensaje=mensaje,
        timestamp=e.timestamp,
        sensor_id=e.sensor_id,
        tipo=e.tipo,
        valor=e.valor,
        parque_id=e.parque_id,
        ubicacion=e.ubicacion,
    )


def classify_event(e: RawEvent) -> ProcessedAlert:
    tipo = e.tipo
    v = e.valor

    # TEMPERATURA
    if tipo == "temperatura":
        n = _num(v)
        if n != n:  # NaN
            return _mk_alert("advertencia", "Temperatura inválida", "Valor de temperatura no numérico", e)
        if n > TEMPERATURA_CRIT:
            return _mk_alert("critico", "Temperatura crítica", f"Temperatura supera los {TEMPERATURA_CRIT}°C", e)
        if n > TEMPERATURA_WARN:
            return _mk_alert("advertencia", "Temperatura elevada", f"Temperatura por encima de {TEMPERATURA_WARN}°C", e)
        return _mk_alert("normal", "Temperatura normal", "Sin novedades", e)

    # HUMO
    if tipo == "humo":
        n = _num(v)
        if n != n:
            return _mk_alert("advertencia", "Lectura de humo inválida", "Valor de humo no numérico", e)
        if n > HUMO_CRIT:
            return _mk_alert("critico", "Humo crítico", f"Niveles de humo > {HUMO_CRIT}", e)
        if n > HUMO_WARN:
            return _mk_alert("advertencia", "Humo elevado", f"Niveles de humo > {HUMO_WARN}", e)
        return _mk_alert("normal", "Humo normal", "Sin novedades", e)

    # VIBRACION
    if tipo == "vibracion":
        n = _num(v)
        if n != n:
            return _mk_alert("advertencia", "Lectura de vibración inválida", "Valor de vibración no numérico", e)
        if n > VIBRACION_CRIT:
            return _mk_alert("critico", "Vibración crítica", f"Niveles de vibración > {VIBRACION_CRIT}", e)
        if n > VIBRACION_WARN:
            return _mk_alert("advertencia", "Vibración elevada", f"Niveles de vibración > {VIBRACION_WARN}", e)
        return _mk_alert("normal", "Vibración normal", "Sin novedades", e)

    # PUERTA
    if tipo == "puerta":
        sv = str(v).strip().lower()
        if sv in ("abierta", "open", "true", "1"):
            return _mk_alert("advertencia", "Puerta abierta", "Se detecta puerta abierta", e)
        if sv in ("cerrada", "closed", "false", "0"):
            return _mk_alert("normal", "Puerta cerrada", "Sin novedades", e)
        return _mk_alert("advertencia", "Estado de puerta desconocido", f"Valor: {v}", e)

    # MOVIMIENTO
    if tipo == "movimiento":
        sv = str(v).strip().lower()
        if sv in ("detectado", "true", "1", "motion", "sí", "si"):
            return _mk_alert("advertencia", "Movimiento detectado", "Se detecta movimiento en zona", e)
        if sv in ("no_detectado", "false", "0", "no"):
            return _mk_alert("normal", "Sin movimiento", "Sin novedades", e)
        return _mk_alert("advertencia", "Lectura de movimiento desconocida", f"Valor: {v}", e)

    # ALARMA MANUAL
    if tipo == "alarma_manual":
        sv = str(v).strip().lower()
        if sv in ("activada", "true", "1", "on"):
            return _mk_alert("critico", "Alarma manual ACTIVADA", "Operador activó la alarma manual", e)
        if sv in ("desactivada", "false", "0", "off"):
            return _mk_alert("normal", "Alarma manual desactivada", "Sin novedades", e)
        return _mk_alert("advertencia", "Estado de alarma manual desconocido", f"Valor: {v}", e)

    # Tipo no contemplado (no debería ocurrir por el modelo)
    return _mk_alert("advertencia", "Evento desconocido", f"Tipo: {tipo} Valor: {v}", e)