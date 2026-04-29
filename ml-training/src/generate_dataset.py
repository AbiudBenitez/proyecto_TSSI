"""Generador de dataset sintético en español para SI-CAD.

Usa plantillas con placeholders aleatorios para producir textos
diversos y realistas en cada una de las 4 categorías. Inyectamos
además un sufijo/prefijo opcional y pequeño ruido para simular
variación natural en vocabulario y longitud.

Ejecutar:
    python -m src.generate_dataset --samples-per-class 300 --seed 42
"""
from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path

from src.categories import CATEGORY_CODES


# ─────────────────────────────────────────────────────────────
# Plantillas por categoría
# ─────────────────────────────────────────────────────────────

CONTABLE_TEMPLATES: list[str] = [
    "Factura n.º {num} emitida al cliente {client} por concepto de {item}. Subtotal: $ {amount}. IVA (16%): $ {iva}. Total: $ {total}. Fecha de emisión: {date}.",
    "Asiento contable de diario: cargo a la cuenta {acct1} por $ {amount}, abono a la cuenta {acct2}. Concepto: {concept}.",
    "Balance general al {date}. Activos totales: $ {amount1}. Pasivos totales: $ {amount2}. Capital contable: $ {amount3}.",
    "Nota de crédito #{num} aplicada al cliente {client} por devolución parcial de mercancía. Monto: $ {amount}. Motivo: {concept}.",
    "Estado de resultados del periodo {period}. Ingresos por ventas: $ {amount1}. Costo de ventas: $ {amount2}. Utilidad neta: $ {amount3}.",
    "Recibo de nómina correspondiente a la quincena {period}. Sueldo bruto: $ {amount1}. Deducciones: $ {amount2}. Neto a pagar: $ {amount3}.",
    "Póliza de egresos n.º {num}. Pago a proveedor {client} por $ {amount} mediante transferencia electrónica. Cuenta afectada: {acct1}.",
    "Conciliación bancaria del mes de {month}. Saldo en libros: $ {amount1}. Saldo en estado de cuenta: $ {amount2}. Diferencia: $ {diff}.",
    "Comprobante Fiscal Digital CFDI con folio {num} por concepto de {item}. Emisor: {client}. Importe: $ {amount}.",
    "Auxiliar de cuenta {acct1} correspondiente al mes {month}. Saldo inicial: $ {amount1}. Cargos: $ {amount2}. Saldo final: $ {amount3}.",
]

TECNICO_TEMPLATES: list[str] = [
    "Reporte técnico: análisis de la falla detectada en el servidor {server}. Se identificó un error de {issue} en el módulo {module}. Se recomienda {action}.",
    "Especificación técnica del componente {comp}. Voltaje de operación: {v}V. Corriente máxima: {i}A. Tolerancia: ±{tol}%. Rango de temperatura: {temp1}°C a {temp2}°C.",
    "Informe de ingeniería sobre el diseño del sistema de {system}. Se recomienda utilizar material {material} por su resistencia a la fatiga y a la corrosión.",
    "Manual de operación del equipo modelo {model}. Temperatura operativa: {temp1}°C. Presión nominal: {press} PSI. Mantenimiento preventivo cada {days} días.",
    "Análisis de rendimiento del sistema en producción. Latencia promedio: {ms}ms. Throughput: {tp} requests/segundo. Uso de CPU: {cpu}%. Uso de RAM: {ram}%.",
    "Documentación técnica de la API REST. Endpoint {endpoint} retorna código {code} ante peticiones malformadas. Tiempo de respuesta p95: {ms}ms.",
    "Procedimiento técnico para la calibración del sensor {comp} del sistema {system}. Precisión alcanzada: ±{tol}%. Frecuencia recomendada: cada {days} días.",
    "Reporte de pruebas de carga. Se simularon {tp} usuarios concurrentes durante {days} minutos. Tasa de error: {err_rate}%. Cuello de botella identificado en {module}.",
    "Estudio técnico del impacto de actualizar el firmware del dispositivo {model} a la versión {fw}. Riesgos: {issue}. Se recomienda realizar pruebas en entorno staging.",
    "Arquitectura del microservicio {module}: implementado en {lang}, desplegado en Kubernetes, conectado a base de datos {db}. Patrón: CQRS con event sourcing.",
]

SOPORTE_TEMPLATES: list[str] = [
    "Ticket #{num}: el usuario reporta que no puede iniciar sesión en la plataforma. El sistema muestra el error '{err}'. Ya se limpiaron las cookies sin éxito.",
    "Incidencia reportada: la aplicación se cierra inesperadamente al intentar {action}. Sistema operativo: {os}. Versión de la app: {fw}.",
    "Solicitud de ayuda: necesito restablecer mi contraseña porque ya no recuerdo la anterior. Mi usuario es {user}. Favor de enviarme el enlace al correo registrado.",
    "Queja del cliente {client}: el producto recibido llegó dañado en el empaque. Solicita reemplazo inmediato o reembolso total.",
    "Problema reportado: la impresora {comp} del área de {dept} no responde. Ya se reinició el equipo pero el problema persiste. Se requiere soporte presencial urgente.",
    "Ticket #{num} - prioridad alta: el servidor de correo dejó de enviar mensajes desde las {time}. Varios usuarios se ven afectados. Favor de atender cuanto antes.",
    "Reporte de usuario: al cargar el reporte de {item} la página queda en blanco por más de {ms} segundos y luego muestra el error '{err}'.",
    "Buenos días, no puedo acceder a la VPN desde mi laptop. El cliente indica '{err}'. Ya reinicié el equipo sin resultado. Mi matrícula es {user}.",
    "Solicitud de asistencia técnica: el botón de exportar a Excel no funciona en el módulo de {module}. Usamos el navegador {os}. Urge resolverlo para cierre mensual.",
    "Incidente #{num}: el sistema de facturación no permite timbrar la factura {fw}. Aparece '{err}'. Necesitamos resolverlo hoy porque es fin de mes.",
]

ADMINISTRATIVO_TEMPLATES: list[str] = [
    "Oficio n.º {num}/{year}: por medio del presente se comunica al personal que a partir del {date} el horario laboral será de {time} a {time2}. Favor de tomar las medidas necesarias.",
    "Memorando interno: se convoca a reunión general del departamento de {dept} el día {date} a las {time} en la sala {room}. Asistencia obligatoria.",
    "Circular {num}: se informa a todo el personal sobre el nuevo procedimiento para solicitudes de vacaciones. Las peticiones se recibirán a través de {action} con al menos {days} días de anticipación.",
    "Comunicado interno: el departamento de {dept} informa del cambio de {concept}. Cualquier duda favor de comunicarse con el coordinador administrativo.",
    "Aviso administrativo: todos los empleados deberán entregar el documento de {doc} antes del {date} en la oficina {room}. En caso contrario no se podrá procesar el pago correspondiente.",
    "Oficio dirigido al jefe del área de {dept}: se solicita la asignación de {item} para el proyecto {project} durante el periodo {period}.",
    "Convocatoria: se invita a los colaboradores de la institución a participar en la capacitación sobre {topic} que se realizará el {date} en el auditorio {room}.",
    "Autorización de salida anticipada para el día {date} a partir de las {time} con motivo de {concept}. Se ruega coordinar con su jefe inmediato.",
    "Memorándum: se recuerda al personal que el plazo para la entrega de {doc} vence el {date}. Los retrasos deberán justificarse por escrito.",
    "Carta de comisión: se designa al Lic. {user} para asistir en representación de la institución al evento '{project}' los días {period}.",
]


# ─────────────────────────────────────────────────────────────
# Pools de placeholders
# ─────────────────────────────────────────────────────────────

POOLS: dict[str, list[str]] = {
    "client": [
        "ACME S.A. de C.V.", "Distribuidora del Norte", "Industrias López",
        "Grupo Comercial Regio", "Servicios Integrales MX", "Proveeduría El Sol",
        "Comercializadora Monterrey", "Constructora Alpha", "Tecnoindustrial del Bajío",
        "Corporativo Sigma", "Alimentos Frescos S.A.", "Papelera Nacional",
    ],
    "item": [
        "servicios profesionales", "venta de mercancía", "renta de equipo",
        "consultoría en TI", "materia prima", "mantenimiento preventivo",
        "licencias de software", "capacitación corporativa", "logística y transporte",
        "insumos de oficina", "equipo de cómputo",
    ],
    "concept": [
        "compra de insumos", "pago a proveedores", "nómina del mes",
        "ajuste de inventario", "renta de oficina", "gastos generales",
        "publicidad y marketing", "servicios públicos", "viáticos",
    ],
    "period": ["enero 2026", "febrero 2026", "marzo 2026", "Q1-2026", "Q2-2026", "1ra quincena", "2da quincena"],
    "month": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre"],
    "acct1": ["1101 Caja", "1102 Bancos", "1201 Clientes", "2101 Proveedores", "4101 Ventas", "5101 Costo de ventas"],
    "acct2": ["1101 Caja", "1102 Bancos", "1201 Clientes", "2101 Proveedores", "4101 Ventas", "5101 Costo de ventas"],
    "date": ["15/01/2026", "28/02/2026", "10/03/2026", "05/04/2026", "20/04/2026", "30/04/2026"],

    "server": ["prod-web-01", "db-master-02", "api-gateway-03", "cache-redis-01", "worker-batch-04"],
    "issue": ["memoria insuficiente", "timeout en consulta", "deadlock de transacciones", "fuga de memoria", "saturación de hilos", "disco lleno"],
    "module": ["autenticación", "facturación", "inventario", "reportes", "notificaciones", "pagos", "búsqueda"],
    "action": ["reiniciar el servicio afectado", "escalar horizontalmente el clúster", "aplicar el parche de seguridad", "optimizar el índice de la tabla"],
    "comp": ["capacitor C-14", "resistencia R-220", "sensor PT-100", "microcontrolador STM32", "módulo WiFi ESP32", "válvula solenoide V-12"],
    "system": ["refrigeración industrial", "control de acceso", "telemetría vehicular", "automatización de planta", "monitoreo remoto"],
    "material": ["acero inoxidable 316", "aluminio aeronáutico 6061", "polímero ABS reforzado", "fibra de carbono"],
    "model": ["MX-3200", "TR-450X", "UltraFlow-V2", "SX-9000", "HyperCore-R1"],
    "endpoint": ["/api/v1/orders", "/api/v1/auth/login", "/api/v1/inventory", "/api/v1/reports/export"],
    "lang": ["Python 3.11", "Go 1.22", "Java 21", "Node.js 20"],
    "db": ["PostgreSQL 16", "MongoDB 7", "MySQL 8", "Redis 7"],
    "fw": ["v2.3.1", "v1.14.0", "v3.0.0-beta", "v4.2.5"],

    "err": [
        "Authentication failed", "Connection timeout", "Internal Server Error 500",
        "Access denied", "Session expired", "Invalid credentials", "Network error",
        "Service unavailable", "Bad gateway 502",
    ],
    "os": ["Windows 11", "Windows 10", "macOS Sonoma", "Ubuntu 22.04", "Chrome 128", "Firefox 129", "Edge 128"],
    "user": ["jperez", "mgonzalez", "lramirez", "ahernandez", "1904987", "2024567", "2025715"],
    "dept": ["Contabilidad", "Recursos Humanos", "Sistemas", "Compras", "Ventas", "Logística", "Servicios Escolares"],

    "doc": ["constancia de situación fiscal", "comprobante de domicilio", "formato de vacaciones", "reporte mensual de actividades", "acta administrativa"],
    "project": ["Modernización del sistema ERP", "Migración a la nube", "Simposio de Innovación", "Congreso FIME 2026"],
    "topic": ["ciberseguridad", "liderazgo efectivo", "normas ISO 9001", "protección de datos personales", "herramientas de IA generativa"],
    "room": ["Sala A-101", "Auditorio principal", "Sala de juntas 3", "Aula 205", "Salón ejecutivo"],
}


# ─────────────────────────────────────────────────────────────
# Generadores de placeholders numéricos
# ─────────────────────────────────────────────────────────────


def _money(rng: random.Random, low: int = 500, high: int = 500_000) -> str:
    val = rng.uniform(low, high)
    return f"{val:,.2f}"


def _fill(template: str, rng: random.Random) -> str:
    """Sustituye los placeholders `{x}` por valores aleatorios de los pools/generadores."""
    out = template
    while "{" in out and "}" in out:
        start = out.index("{")
        end = out.index("}", start)
        key = out[start + 1 : end]

        if key in POOLS:
            value = rng.choice(POOLS[key])
        elif key in {"num"}:
            value = str(rng.randint(1000, 999_999))
        elif key == "year":
            value = str(rng.choice([2024, 2025, 2026]))
        elif key in {"amount", "amount1", "amount2", "amount3", "iva", "total", "diff"}:
            value = _money(rng)
        elif key == "v":
            value = str(rng.choice([3.3, 5, 12, 24, 48]))
        elif key == "i":
            value = f"{rng.uniform(0.1, 20):.2f}"
        elif key == "tol":
            value = str(rng.choice([1, 2, 5, 10]))
        elif key in {"temp", "temp1"}:
            value = str(rng.randint(-20, 40))
        elif key == "temp2":
            value = str(rng.randint(60, 120))
        elif key == "press":
            value = str(rng.randint(20, 250))
        elif key == "days":
            value = str(rng.choice([7, 15, 30, 45, 60, 90]))
        elif key == "ms":
            value = str(rng.randint(50, 2500))
        elif key == "tp":
            value = str(rng.randint(50, 5000))
        elif key == "cpu":
            value = str(rng.randint(20, 98))
        elif key == "ram":
            value = str(rng.randint(30, 90))
        elif key == "code":
            value = str(rng.choice([400, 401, 403, 404, 500, 502, 503]))
        elif key == "err_rate":
            value = f"{rng.uniform(0.1, 8.0):.2f}"
        elif key in {"time", "time2"}:
            hh = rng.randint(7, 19)
            mm = rng.choice([0, 15, 30, 45])
            value = f"{hh:02d}:{mm:02d}"
        else:
            # fallback: deja el placeholder visible (marcador útil en debug)
            value = f"<{key}>"

        out = out[:start] + value + out[end + 1 :]
    return out


# Pequeñas variaciones estilísticas para añadir ruido natural
PREFIXES: list[str] = ["", "", "", "Asunto: ", "Doc: ", "Referencia: "]
SUFFIXES: list[str] = [
    "",
    "",
    " Favor de confirmar recepción.",
    " Quedo atento a sus comentarios.",
    " Saludos cordiales.",
    " Atentamente.",
]


def _render(templates: list[str], rng: random.Random) -> str:
    tpl = rng.choice(templates)
    body = _fill(tpl, rng)
    return f"{rng.choice(PREFIXES)}{body}{rng.choice(SUFFIXES)}".strip()


TEMPLATE_MAP: dict[str, list[str]] = {
    "CONTABLE": CONTABLE_TEMPLATES,
    "TECNICO": TECNICO_TEMPLATES,
    "SOPORTE": SOPORTE_TEMPLATES,
    "ADMINISTRATIVO": ADMINISTRATIVO_TEMPLATES,
}


def generate(samples_per_class: int, seed: int = 42) -> list[tuple[str, str]]:
    """Genera el dataset balanceado. Devuelve lista de `(text, label)`."""
    rng = random.Random(seed)
    rows: list[tuple[str, str]] = []
    for code in CATEGORY_CODES:
        templates = TEMPLATE_MAP[code]
        for _ in range(samples_per_class):
            rows.append((_render(templates, rng), code))
    rng.shuffle(rows)
    return rows


def save_csv(rows: list[tuple[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, quoting=csv.QUOTE_ALL)
        writer.writerow(["text", "label"])
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generador de dataset sintético SI-CAD.")
    parser.add_argument("--samples-per-class", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "raw" / "dataset.csv",
    )
    args = parser.parse_args()

    rows = generate(args.samples_per_class, args.seed)
    save_csv(rows, args.output)

    from collections import Counter
    dist = Counter(label for _, label in rows)
    print(f"✔ Generadas {len(rows)} muestras → {args.output}")
    for code, n in dist.items():
        print(f"   - {code}: {n}")


if __name__ == "__main__":  # pragma: no cover
    main()
