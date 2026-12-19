from __future__ import annotations

import base64
import hmac
import math
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from google.api_core.exceptions import GoogleAPIError
from google.auth.exceptions import GoogleAuthError
from pydantic import AwareDatetime, BaseModel, Field, field_validator
from starlette.concurrency import run_in_threadpool

from fierro_api import __version__, asistente, google_auth, journal, waitlist
from fierro_api import admin as admin_mod
from fierro_api import animals as animals_mod
from fierro_api import demo as demo_mod
from fierro_api import dinero as cuentas
from fierro_api import dinero_store as dinero
from fierro_api import journal_attachments as media
from fierro_api.auth import (
    AuthError,
    AuthUser,
    authenticate,
    create_user,
    issue_api_key,
    list_api_keys,
    revoke_all_api_keys,
    revoke_api_key,
    user_for_api_key,
)
from fierro_api.dinero_models import (
    Kind,
    MovementIn,
    MovementList,
    MovementOut,
    PriceHistory,
    VoidIn,
)
from fierro_api.media_storage import MediaStorage, StorageError, build_storage
from fierro_api.media_validation import MAX_MEDIA_BYTES, MediaError
from fierro_api.settings import Settings
from fierro_api.store import SALUD_CAMPOS, build_store

settings = Settings.from_env()
# Antes de tocar la base: en stage o production, una config incompleta aborta
# el arranque en vez de degradar a un almacenamiento efimero.
settings.validate()
store = build_store(dsn=settings.dsn, db_path=settings.db_path)

app = FastAPI(title="Fierro API", version=__version__)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_methods=["*"],
    allow_headers=["*"],
)


class WeightReadingIn(BaseModel):
    event_id: str
    device_id: str
    tag_id: str
    weight_kg: float
    captured_at: str
    stable: bool = True
    source: str = "unknown"


class ReadingsBatchIn(BaseModel):
    readings: list[WeightReadingIn] = Field(default_factory=list)


class LoginIn(BaseModel):
    email: str
    password: str


class WaitlistIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    stations: int = Field(ge=1, le=1000, strict=True)
    consent: Literal[True]
    website: str = Field(default="", max_length=0)

    @field_validator("name", "email", mode="before")
    @classmethod
    def normalize_contact(cls, value: Any, info: Any) -> Any:
        if isinstance(value, str):
            value = value.strip()
            return value.lower() if info.field_name == "email" else value
        return value


class GoogleLoginIn(BaseModel):
    id_token: str


class AnimalIn(BaseModel):
    alias: str | None = None
    notes: str | None = None


JournalCategory = Literal[
    "observacion", "alimentacion", "manejo", "salud",
    "clima", "insumos", "equipo", "general",
]


class JournalIn(BaseModel):
    entry_id: UUID
    occurred_at: AwareDatetime
    category: JournalCategory
    body: str = Field(min_length=1, max_length=4000)

    @field_validator("body")
    @classmethod
    def non_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Escribe una anotación")
        return value


class DiarioIn(JournalIn):
    """Entrada del diario del rancho: sin animal o con varios (#149)."""

    animals: list[str] = Field(default_factory=list, max_length=100)

    @field_validator("animals")
    @classmethod
    def clean_tags(cls, value: list[str]) -> list[str]:
        tags = [tag.strip() for tag in value]
        if any(not tag or len(tag) > 64 for tag in tags):
            raise ValueError("Cada arete debe tener entre 1 y 64 caracteres")
        return tags


class JournalSearchEntry(BaseModel):
    entry_id: UUID
    occurred_at: AwareDatetime
    created_at: AwareDatetime
    category: JournalCategory
    body: str
    author: str
    animals: list[str]
    excerpt: str = Field(description="Fragmento de texto con coincidencias entre [[ y ]].")


class JournalSearchOut(BaseModel):
    entries: list[JournalSearchEntry]


class OrgIn(BaseModel):
    slug: str = Field(min_length=2, max_length=60)
    name: str = Field(min_length=2, max_length=120)


class RanchIn(BaseModel):
    slug: str = Field(min_length=2, max_length=60)
    name: str = Field(min_length=2, max_length=120)


class DeviceIn(BaseModel):
    org: str
    ranch: str


class UserIn(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    full_name: str | None = None
    org: str | None = None
    is_superuser: bool = False


class TurnoIn(BaseModel):
    rol: Literal["usuario", "asistente"]
    texto: str = Field(max_length=4000)


class PreguntaIn(BaseModel):
    pregunta: str = Field(min_length=1, max_length=300)
    previos: list[TurnoIn] = Field(default_factory=list, max_length=20)


class HeartbeatIn(BaseModel):
    pending_count: int = 0
    agent_version: str | None = None
    uptime_s: int | None = None
    # Salud de la estacion (#184). Opcionales: un agente viejo no los manda, y
    # `null` significa "no aplica o no se pudo leer", nunca 0.
    disk_used_pct: float | None = Field(default=None, ge=0, le=100)
    cpu_temp_c: float | None = None
    # Mascara de 32 bits de `vcgencmd get_throttled`.
    throttled: int | None = Field(default=None, ge=0, le=0xFFFFFFFF)
    clock_synced: bool | None = None
    hw_rev: str | None = None
    last_sync_ok_at: AwareDatetime | None = None
    last_error: str | None = None

    @field_validator("disk_used_pct", "cpu_temp_c", mode="before")
    @classmethod
    def _sin_nan(cls, valor: Any) -> Any:
        # NaN/Infinity = lectura que no sirve: null, no 422 (el 422 ni siquiera
        # se puede serializar con NaN adentro) ni guardarlo (GET /v1/devices
        # no podria devolverlo).
        if isinstance(valor, float) and not math.isfinite(valor):
            return None
        return valor

    @field_validator("hw_rev", "last_error")
    @classmethod
    def _recortar(cls, valor: str | None) -> str | None:
        # Recortar en vez de rechazar: un 422 tiraria el heartbeat entero, y el
        # heartbeat es lo unico que dice si la estacion esta viva. Sin \x00:
        # Postgres no lo acepta en TEXT. Vacio = no reportado.
        if valor is None:
            return None
        valor = valor.replace("\x00", "").strip()[:1000]
        return valor or None


@app.get("/health")
def health() -> dict[str, Any]:
    # El entorno viaja en /health: es como el despliegue confirma que la
    # imagen que corre es la que se esperaba.
    return {"ok": True, "version": __version__, "env": settings.env}


# ---------------------------------------------------------------------------
# Autenticacion
# ---------------------------------------------------------------------------

bearer = HTTPBearer(auto_error=False)

# Annotated en vez de Depends() como default: es el estilo recomendado de
# FastAPI y evita el B008 de ruff.
BearerCreds = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


def _require_postgres() -> str:
    """Los usuarios viven solo en Postgres; SQLite es laboratorio de un inquilino."""
    if not settings.dsn:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="La autenticacion requiere Postgres. Define FIERRO_API_DSN.",
        )
    return settings.dsn


def _session_response(dsn: str, user: AuthUser, origen: str) -> dict[str, Any]:
    """Emite la API key. La version en claro se devuelve UNA sola vez."""
    key = issue_api_key(
        dsn,
        user_id=user.id,
        name=origen,
        ttl_days=settings.api_key_ttl_days or None,
    )
    return {**key, "token_type": "bearer", "user": user.to_public()}


@app.get("/v1/auth/config")
def auth_config() -> dict[str, Any]:
    """Configuracion publica que la PWA necesita antes de que alguien entre.

    El client ID de OAuth es publico por diseno: viaja en el bundle de
    cualquier app con Google Sign-In. Servirlo desde aqui, en vez de inyectarlo
    al construir el front, deja una sola fuente de verdad y hace que cambiarlo
    no requiera reconstruir ni redesplegar la PWA.
    """
    # La lista de proveedores la decide la API, no el front. Agregar uno es
    # implementar su verificacion aqui y anadirlo a esta lista; la PWA dibuja
    # los que reciba. Nunca se anuncia uno que no funcione: un boton que falla
    # es peor que un boton que no esta.
    google_listo = bool(settings.google_client_id and settings.dsn)
    providers = []
    if google_listo:
        providers.append({"id": "google", "name": "Google"})

    return {
        "providers": providers,
        "google_client_id": settings.google_client_id,
        "google_enabled": google_listo,
        "env": settings.env,
    }


@app.post("/v1/auth/google")
def login_google(body: GoogleLoginIn) -> dict[str, Any]:
    """Cambia un ID token de Google por una API key nuestra.

    Google solo confirma el correo. El alta es por invitacion: si ese correo no
    esta dado de alta, no hay acceso aunque la cuenta de Google sea valida.
    """
    dsn = _require_postgres()
    if not settings.google_client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El inicio de sesion con Google no esta configurado "
            "(falta FIERRO_GOOGLE_CLIENT_ID).",
        )

    try:
        identity = google_auth.verify_id_token(
            body.id_token, client_id=settings.google_client_id
        )
        user = google_auth.user_for_identity(dsn, identity)
    except AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
        ) from exc

    return _session_response(dsn, user, "google")


@app.post("/v1/auth/login")
def login(body: LoginIn) -> dict[str, Any]:
    """Via de respaldo con contrasena, para cuentas administrativas.

    El camino normal de las personas es /v1/auth/google.
    """
    dsn = _require_postgres()
    try:
        # argon2 tarda ~50-100 ms a proposito: es el freno natural a la fuerza
        # bruta mientras no haya limitacion de intentos.
        user = authenticate(dsn, body.email, body.password)
    except AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
        ) from exc

    return _session_response(dsn, user, "contrasena")


# Usuario sintetico del modo laboratorio. Existe para que el flujo
# hello-world del README siga funcionando sin Postgres ni usuarios.
#
# Es seguro porque settings.validate() prohibe SQLite en stage y production:
# un entorno desplegado no puede caer aqui por accidente.
LAB_USER = AuthUser(
    id=0,
    email="laboratorio@local",
    org_id=None,
    org_slug=None,
    is_superuser=True,
    full_name="Modo laboratorio",
)


def current_user(creds: BearerCreds) -> AuthUser:
    if not settings.dsn:
        # SQLite: sin tablas de usuarios ni de organizaciones. Exigir
        # credencial aqui solo romperia el laboratorio sin proteger nada,
        # porque tampoco hay varios inquilinos que separar.
        return LAB_USER

    if creds is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Falta el encabezado Authorization",
        )
    dsn = _require_postgres()

    # La llave se resuelve contra la base en cada request. Eso es lo que hace
    # que revocarla surta efecto de inmediato.
    user = user_for_api_key(dsn, creds.credentials)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credencial invalida, revocada o expirada",
        )
    return user


CurrentUser = Annotated[AuthUser, Depends(current_user)]


def superuser(user: CurrentUser) -> AuthUser:
    """Solo superusuarios. Un 403 explicito, no un 404 que confunda.

    Devolver 404 para esconder que la ruta existe suena prudente y no lo es:
    quien administra necesita distinguir "no tengo permiso" de "escribi mal la
    URL", y la ruta no es un secreto.
    """
    if not user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo un superusuario puede administrar organizaciones y usuarios",
        )
    return user


SuperUser = Annotated[AuthUser, Depends(superuser)]


@app.get("/v1/auth/me")
def me(user: CurrentUser) -> dict[str, Any]:
    return user.to_public()


@app.get("/v1/auth/keys")
def get_keys(user: CurrentUser) -> dict[str, Any]:
    """Sesiones abiertas. Nunca devuelve la llave, solo su prefijo."""
    return {"keys": list_api_keys(_require_postgres(), user.id)}


@app.delete("/v1/auth/keys/{key_id}")
def delete_key(key_id: int, user: CurrentUser) -> dict[str, Any]:
    # Acotado al propio usuario: nadie revoca sesiones ajenas por id.
    if not revoke_api_key(_require_postgres(), user_id=user.id, key_id=key_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Esa credencial no existe o ya estaba revocada",
        )
    return {"ok": True, "revoked": key_id}


@app.post("/v1/auth/logout-all")
def logout_all(user: CurrentUser) -> dict[str, Any]:
    """Cerrar sesion en todos los dispositivos, la actual incluida."""
    return {"ok": True, "revoked": revoke_all_api_keys(_require_postgres(), user.id)}


# ---------------------------------------------------------------------------
# Alcance por organizacion
# ---------------------------------------------------------------------------


def _scope(user: AuthUser, org: str | None = None) -> str | None:
    """Organizacion a la que se acota la consulta. None = sin restringir.

    Solo el superusuario recibe None, y solo si no pide una con `org`. Un
    usuario normal sin organizacion seria un None accidental, es decir acceso
    total: eso se corta aqui con un 403. No ver nada es infinitamente mejor
    que verlo todo.

    Un usuario normal puede pedir con `org` el rancho demo de su cuenta (016).
    Cualquier otro `org` se ignora y queda en la suya, como siempre: nunca
    abre una organizacion ajena (ver test_aislamiento).
    """
    if user.is_superuser:
        return org or None
    if not user.org_slug:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tu cuenta no tiene organizacion asignada. Contacta a un administrador.",
        )
    if org and org == user.demo_org_slug:
        return org
    return user.org_slug


def _encode_cursor(row: dict[str, Any]) -> str:
    crudo = f"{row['captured_at']}|{row['event_id']}"
    return base64.urlsafe_b64encode(crudo.encode()).decode()


def _decode_cursor(cursor: str | None) -> tuple[str, str] | None:
    if not cursor:
        return None
    try:
        captured_at, event_id = base64.urlsafe_b64decode(cursor).decode().split("|", 1)
    except Exception as exc:  # noqa: BLE001 - cursor manipulado o de otra version
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Cursor invalido"
        ) from exc
    return captured_at, event_id


# ---------------------------------------------------------------------------
# Fichas de animales
# ---------------------------------------------------------------------------


def _write_scope(user: AuthUser, org: str | None) -> str:
    """Organizacion sobre la que se escribe.

    Un superusuario no tiene organizacion propia, asi que para escribir tiene
    que decir cual. Adivinarla seria escribir en el rancho equivocado.
    """
    if user.is_superuser:
        if not org:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Como superusuario, indica la organizacion con ?org=<slug>",
            )
        return org
    return _scope(user, org)  # type: ignore[return-value]


@app.post("/v1/dinero/movimientos", response_model=MovementOut)
def post_money(body: MovementIn, user: CurrentUser,
               org: str | None = Query(default=None)) -> dict[str, Any]:
    """Captura manual confirmada. Reintentar con el mismo UUID y contenido."""
    scope = _write_scope(user, org)
    try:
        return dinero.add(_require_postgres(), org=scope, author_id=user.id, movement=body)
    except dinero.MovementConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/v1/dinero/movimientos/{movement_id}/anular", response_model=MovementOut)
def void_money(movement_id: UUID, body: VoidIn, user: CurrentUser,
               org: str | None = Query(default=None)) -> dict[str, Any]:
    """Inserta una anulación; conserva la fila original sin cambios."""
    scope = _write_scope(user, org)
    try:
        return dinero.void(_require_postgres(), org=scope, author_id=user.id,
                           original_id=movement_id, operation=body)
    except dinero.MovementMissing as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except dinero.MovementConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/v1/dinero/movimientos", response_model=MovementList)
def get_money(user: CurrentUser, org: str | None = Query(default=None),
              animal: str | None = Query(default=None),
              desde: Annotated[date | None, Query()] = None,
              hasta: Annotated[date | None, Query()] = None,
              kind: Annotated[Kind | None, Query()] = None,
              estado: Literal["vigente", "anulado", "anulacion", "todos"] = "vigente",
              ) -> dict[str, Any]:
    """Movimientos por fecha de evento, extremos inclusivos. Decimales en texto."""
    scope = _write_scope(user, org)
    if desde is not None and hasta is not None and hasta < desde:
        raise HTTPException(status_code=422, detail="hasta debe ser igual o posterior a desde")
    return {"movements": dinero.list_movements(
        _require_postgres(), org=scope, animal=animal, desde=desde, hasta=hasta,
        kind=kind, estado=estado,
    )}


@app.get("/v1/dinero/precio", response_model=PriceHistory)
def get_money_price(user: CurrentUser,
                    org: str | None = Query(default=None)) -> dict[str, Any]:
    """Último precio confirmado con fecha <= hoy UTC, e historial completo."""
    return dinero.price(_require_postgres(), org=_write_scope(user, org))


# Paginas al leer TODAS las lecturas de una organizacion para las cuentas.
PAGINA_CUENTAS = 1000


def _todas_las_lecturas(org: str, tag_id: str | None = None) -> list[dict[str, Any]]:
    """Todas, no una pagina (criterio de #79): recorre el cursor hasta el final."""
    lecturas: list[dict[str, Any]] = []
    cursor: tuple[str, str] | None = None
    while True:
        pagina = store.list_readings(
            limit=PAGINA_CUENTAS, org_slug=org, tag_id=tag_id, cursor=cursor
        )
        lecturas.extend(pagina)
        if len(pagina) < PAGINA_CUENTAS:
            return lecturas
        cursor = (str(pagina[-1]["captured_at"]), str(pagina[-1]["event_id"]))


def _hato_cuentas(dsn: str, org: str) -> dict[str, dict[str, Any]]:
    # Etapa 1: el corral es etiqueta libre del gasto; ningun animal tiene corral
    # asignado todavia, asi que un gasto de corral queda a la vista sin asignar.
    return {a["tag_id"]: {"corral": None} for a in animals_mod.list_animals(dsn, org_slug=org)}


def _hoy() -> date:
    return datetime.now(UTC).date()


@app.get("/v1/animals/{tag_id}/dinero")
def get_animal_money(
    tag_id: str, user: CurrentUser, org: str | None = Query(default=None),
    dia: Annotated[date | None, Query()] = None,
) -> dict[str, Any]:
    """Cuanto vale, cuanto lleva metido y cuanto gana al dia, al cierre de `dia` (UTC)."""
    dsn = _require_postgres()
    scope = _write_scope(user, org)
    try:
        estado = cuentas.estado_animal(
            tag_id, dia or _hoy(), _todas_las_lecturas(scope, tag_id),
            dinero.list_movements(dsn, org=scope), _hato_cuentas(dsn, scope),
        )
    except cuentas.AreteDesconocido as exc:
        raise HTTPException(status_code=404, detail="Animal no encontrado") from exc
    except ValueError as exc:
        # Datos contradictorios (dos ventas, venta antes de la compra): se dicen.
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return cuentas.para_json(estado)  # type: ignore[no-any-return]


@app.get("/v1/hato/dinero")
def get_herd_money(
    user: CurrentUser, org: str | None = Query(default=None),
    mes: Annotated[str | None, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")] = None,
) -> dict[str, Any]:
    """En que se fue el dinero del mes (AAAA-MM) y cada vaca al cierre del mes o de hoy."""
    dsn = _require_postgres()
    scope = _write_scope(user, org)
    hoy = _hoy()
    desde = date.fromisoformat(f"{mes}-01") if mes else hoy.replace(day=1)
    if desde > hoy:
        raise HTTPException(status_code=422, detail="El mes todavia no empieza")
    siguiente = date(desde.year + desde.month // 12, desde.month % 12 + 1, 1)
    dia = min(hoy, siguiente - timedelta(days=1))
    try:
        resumen = cuentas.dinero_del_hato(
            desde, dia, _todas_las_lecturas(scope),
            dinero.list_movements(dsn, org=scope), _hato_cuentas(dsn, scope),
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return cuentas.para_json(resumen)  # type: ignore[no-any-return]


@app.get("/v1/animals")
def get_animals(user: CurrentUser, org: str | None = Query(default=None)) -> dict[str, Any]:
    return {"animals": animals_mod.list_animals(_require_postgres(), org_slug=_scope(user, org))}


def _journal_cursor(cursor: str | None) -> tuple[datetime, UUID] | None:
    if not cursor:
        return None
    try:
        decoded = _decode_cursor(cursor)
        if decoded is None:
            raise ValueError("cursor vacío")
        date, key = decoded
        parsed = datetime.fromisoformat(date)
        if parsed.tzinfo is None:
            raise ValueError("fecha sin zona")
        return parsed, UUID(key)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail="Cursor inválido") from exc


def _journal_page(entries: list[dict[str, Any]], limit: int) -> dict[str, Any]:
    next_cursor = None
    if len(entries) == limit:
        last = entries[-1]
        next_cursor = _encode_cursor({
            "captured_at": last["occurred_at"], "event_id": last["entry_id"],
        })
    return {"entries": entries, "next_cursor": next_cursor}


def _aware(value: datetime | None, name: str) -> datetime | None:
    if value is not None and value.tzinfo is None:
        raise HTTPException(
            status_code=400, detail=f"`{name}` necesita zona horaria (por ejemplo Z o -06:00)",
        )
    return value


@app.post("/v1/journal")
def post_journal(
    body: DiarioIn, user: CurrentUser, org: str | None = Query(default=None),
) -> dict[str, Any]:
    """Entrada del diario del rancho, con 0..n animales. Idempotente por `entry_id`."""
    data = body.model_dump()
    tags = data.pop("animals")
    try:
        return journal.add_journal_entry(
            _require_postgres(), org=_write_scope(user, org), author_id=user.id,
            tags=tags, **data,
        )
    except journal.EntryConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/v1/journal")
def get_journal(
    user: CurrentUser,
    org: str | None = Query(default=None),
    desde: Annotated[datetime | None, Query()] = None,
    hasta: Annotated[datetime | None, Query()] = None,
    tag: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    cursor: str | None = Query(default=None),
) -> dict[str, Any]:
    """Diario de la organización. `desde` inclusivo, `hasta` exclusivo."""
    entries = journal.list_journal(
        _require_postgres(), org=_write_scope(user, org), limit=limit, tag=tag,
        desde=_aware(desde, "desde"), hasta=_aware(hasta, "hasta"),
        before=_journal_cursor(cursor),
    )
    return _journal_page(entries, limit)


@app.get("/v1/journal/search", response_model=JournalSearchOut)
def search_journal(
    user: CurrentUser,
    q: Annotated[str, Query(min_length=1, max_length=300, pattern=r"\S")],
    org: str | None = Query(default=None),
    tag: str | None = Query(default=None),
    desde: Annotated[datetime | None, Query()] = None,
    hasta: Annotated[datetime | None, Query()] = None,
    limit: int = Query(default=10, ge=1, le=100),
) -> dict[str, Any]:
    """Busca por texto en el Diario, dentro del alcance de la sesion."""
    entries = journal.search(
        _require_postgres(), org=_write_scope(user, org), query=q, tag=tag,
        desde=_aware(desde, "desde"), hasta=_aware(hasta, "hasta"), limit=limit,
    )
    return {"entries": entries}


@app.post("/v1/animals/{tag_id}/journal")
def post_animal_journal(
    tag_id: str, body: JournalIn, user: CurrentUser,
    org: str | None = Query(default=None),
) -> dict[str, Any]:
    try:
        return journal.add_entry(
            _require_postgres(), org=_write_scope(user, org), tag=tag_id,
            author_id=user.id, **body.model_dump(),
        )
    except journal.EntryConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/v1/animals/{tag_id}/journal")
def get_animal_journal(
    tag_id: str, user: CurrentUser, org: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    cursor: str | None = Query(default=None),
) -> dict[str, Any]:
    entries = journal.list_entries(
        _require_postgres(), org=_write_scope(user, org), tag=tag_id,
        limit=limit, before=_journal_cursor(cursor),
    )
    return _journal_page(entries, limit)


def media_storage() -> MediaStorage:
    return build_storage(settings.media_bucket, settings.media_dir, settings.is_deployed)


MediaStore = Annotated[MediaStorage, Depends(media_storage)]


@app.exception_handler(media.AttachmentMissing)
@app.exception_handler(media.AttachmentConflict)
@app.exception_handler(MediaError)
@app.exception_handler(StorageError)
@app.exception_handler(GoogleAPIError)
@app.exception_handler(GoogleAuthError)
async def media_failure(_request: Request, exc: Exception) -> JSONResponse:
    codes: dict[type[Exception], int] = {
        media.AttachmentMissing: 404, media.AttachmentConflict: 409, MediaError: 400,
    }
    code = codes.get(type(exc), 503)
    detail = str(exc) if code != 503 else "El archivo no esta disponible. Reintenta el mismo envio."
    return JSONResponse(status_code=code, content={"detail": detail},
                        headers={"Cache-Control": "private, no-store"})


@app.post("/v1/journal/{entry_id}/attachments", response_model=media.AttachmentOut)
@app.post("/v1/animals/{tag_id}/journal/{entry_id}/attachments",
          response_model=media.AttachmentOut)
async def post_journal_attachment(
    entry_id: UUID, user: CurrentUser, storage: MediaStore,
    attachment_id: Annotated[UUID, Form()], kind: Annotated[Literal["photo", "audio"], Form()],
    file: Annotated[UploadFile, File()], org: str | None = Query(default=None),
    tag_id: str | None = None,
) -> dict[str, Any]:
    scope = _write_scope(user, org)
    raw = await file.read(MAX_MEDIA_BYTES + 1)
    result: dict[str, Any] = await run_in_threadpool(media.upload,
        _require_postgres(), org=scope, entry_id=entry_id, attachment_id=attachment_id,
        kind=kind, raw=raw, content_type=file.content_type or "", storage=storage, tag=tag_id,
    )
    return result


@app.get("/v1/journal/{entry_id}/attachments", response_model=media.AttachmentList)
@app.get("/v1/animals/{tag_id}/journal/{entry_id}/attachments",
         response_model=media.AttachmentList)
def get_journal_attachments(
    entry_id: UUID, user: CurrentUser, response: Response, org: str | None = Query(default=None),
    tag_id: str | None = None,
) -> dict[str, Any]:
    response.headers["Cache-Control"] = "private, no-store"
    return {"attachments": media.list_for_entry(
        _require_postgres(), org=_write_scope(user, org), entry_id=entry_id, tag=tag_id,
    )}


@app.get("/v1/journal/{entry_id}/attachments/{attachment_id}",
         response_model=media.AttachmentLocation)
@app.get("/v1/animals/{tag_id}/journal/{entry_id}/attachments/{attachment_id}",
         response_model=media.AttachmentLocation)
def get_journal_attachment(
    entry_id: UUID, attachment_id: UUID, user: CurrentUser, storage: MediaStore, response: Response,
    org: str | None = Query(default=None), tag_id: str | None = None,
) -> dict[str, Any]:
    from urllib.parse import urlencode

    scope = _write_scope(user, org)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    row = media.locate(
        _require_postgres(), org=scope, entry_id=entry_id, attachment_id=attachment_id, tag=tag_id,
    )
    signed = storage.signed_url(row["storage_key"], row["storage_generation"])
    local = (f"/v1/journal/{entry_id}/attachments/{attachment_id}/content"
             f"?{urlencode({'org': scope})}")
    return {"url": signed or local, "expires_at": datetime.now(UTC) + timedelta(minutes=5),
            "content_type": row["content_type"]}


@app.get("/v1/journal/{entry_id}/attachments/{attachment_id}/content")
@app.get("/v1/animals/{tag_id}/journal/{entry_id}/attachments/{attachment_id}/content")
def get_journal_attachment_content(
    entry_id: UUID, attachment_id: UUID, user: CurrentUser, storage: MediaStore,
    org: str | None = Query(default=None), tag_id: str | None = None,
) -> Response:
    row = media.locate(
        _require_postgres(), org=_write_scope(user, org), entry_id=entry_id,
        attachment_id=attachment_id, tag=tag_id,
    )
    return Response(
        content=storage.read(row["storage_key"], row["storage_generation"]),
        media_type=row["content_type"], headers={
            "X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=300",
            "Content-Disposition": "inline",
        },
    )


@app.get("/v1/animals/{tag_id}/readings")
def get_animal_readings(
    tag_id: str,
    user: CurrentUser,
    org: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=200),
    cursor: str | None = Query(default=None),
) -> dict[str, Any]:
    """Historial de una ficha, sin mezclar aretes de otras organizaciones."""
    _require_postgres()
    readings = store.list_readings(
        limit=limit,
        org_slug=_write_scope(user, org),
        tag_id=tag_id,
        cursor=_decode_cursor(cursor),
    )
    siguiente = _encode_cursor(readings[-1]) if len(readings) == limit else None
    return {"readings": readings, "next_cursor": siguiente}


@app.get("/v1/animals/{tag_id}")
def get_animal(
    tag_id: str, user: CurrentUser, org: str | None = Query(default=None)
) -> dict[str, Any]:
    # El mismo arete puede existir en dos organizaciones: sin org explicita el
    # superusuario recibiria la primera que aparezca, no la que selecciono.
    animal = animals_mod.get_animal(
        _require_postgres(), tag_id=tag_id, org_slug=_write_scope(user, org)
    )
    if animal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Animal no encontrado")
    return animal


@app.put("/v1/animals/{tag_id}")
def put_animal(
    tag_id: str,
    body: AnimalIn,
    user: CurrentUser,
    org: str | None = Query(default=None),
) -> dict[str, Any]:
    try:
        return animals_mod.upsert_animal(
            _require_postgres(),
            org_slug=_write_scope(user, org),
            tag_id=tag_id,
            alias=body.alias,
            notes=body.notes,
            author_id=user.id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@app.post("/v1/animals/{tag_id}/photo")
async def post_animal_photo(
    tag_id: str,
    user: CurrentUser,
    file: Annotated[UploadFile, File()],
    org: str | None = Query(default=None),
) -> dict[str, Any]:
    dsn = _require_postgres()
    org_slug = _write_scope(user, org)

    raw = await file.read()
    try:
        content_type = animals_mod.validate_photo(raw, file.content_type)
    except animals_mod.PhotoError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc

    try:
        return animals_mod.save_photo(
            dsn, org_slug=org_slug, tag_id=tag_id, raw=raw, content_type=content_type
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@app.get("/v1/animals/{tag_id}/photo")
def get_animal_photo(
    tag_id: str, user: CurrentUser, org: str | None = Query(default=None)
) -> Response:
    photo = animals_mod.load_photo(
        _require_postgres(), tag_id=tag_id, org_slug=_write_scope(user, org)
    )
    if photo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sin foto")

    return Response(
        content=photo.bytes_,
        media_type=photo.content_type,
        headers={
            # nosniff: aunque el tipo se valida contra los bytes magicos al
            # subir, servir contenido de usuario desde nuestro origen sin esto
            # deja la puerta abierta a que el navegador lo reinterprete.
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=300",
        },
    )


@app.delete("/v1/animals/{tag_id}/photo")
def delete_animal_photo(
    tag_id: str, user: CurrentUser, org: str | None = Query(default=None)
) -> dict[str, Any]:
    borrada = animals_mod.delete_photo(
        _require_postgres(), tag_id=tag_id, org_slug=_write_scope(user, org)
    )
    if not borrada:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sin foto")
    return {"ok": True, "tag_id": tag_id}


# Sin autenticacion a proposito: es el camino de ingest de las estaciones, y
# todavia no existe la API key por device (ticket E0-T2). Cerrar esto antes
# de que exista dejaria a las estaciones sin poder reportar, que es
# exactamente lo que el invariante raiz prohibe.
@app.post("/v1/readings")
def post_readings(body: WeightReadingIn | ReadingsBatchIn) -> dict[str, Any]:
    if isinstance(body, WeightReadingIn):
        items = [body.model_dump()]
    else:
        items = [r.model_dump() for r in body.readings]
    accepted, duplicates = store.upsert_readings(items)
    return {
        "accepted_ids": accepted,
        "duplicate_ids": duplicates,
        "count": len(accepted),
    }


@app.get("/v1/readings")
def get_readings(
    user: CurrentUser,
    limit: int = Query(default=50, ge=1, le=200),
    cursor: str | None = Query(default=None),
    device_id: str | None = Query(default=None),
    tag_id: str | None = Query(default=None),
    org: str | None = Query(default=None),
) -> dict[str, Any]:
    """Lecturas de la organizacion del usuario. El superusuario las ve todas."""
    readings = store.list_readings(
        limit=limit,
        org_slug=_scope(user, org),
        device_id=device_id,
        tag_id=tag_id,
        cursor=_decode_cursor(cursor),
    )
    # Solo hay siguiente pagina si la actual vino llena. Con menos filas que el
    # limite, ya se llego al final.
    siguiente = _encode_cursor(readings[-1]) if len(readings) == limit else None
    return {"readings": readings, "next_cursor": siguiente}


@app.post("/v1/devices/{device_id}/heartbeat")
def post_heartbeat(device_id: str, body: HeartbeatIn) -> dict[str, Any]:
    store.heartbeat(
        device_id,
        pending_count=body.pending_count,
        agent_version=body.agent_version,
        uptime_s=body.uptime_s,
        salud=body.model_dump(include=set(SALUD_CAMPOS)),
    )
    return {"ok": True, "device_id": device_id}


@app.get("/v1/devices")
def get_devices(user: CurrentUser, org: str | None = Query(default=None)) -> dict[str, Any]:
    return {"devices": store.list_devices(org_slug=_scope(user, org))}


# ---------------------------------------------------------------------------
# Administracion: organizacion -> rancho -> estacion, y usuarios
#
# Todo esto solo existia por CLI, lo que obligaba a tener acceso directo a la
# base para dar de alta a alguien. Solo superusuarios.
# ---------------------------------------------------------------------------


def _datos(exc: admin_mod.ErrorDeDatos) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@app.get("/v1/orgs")
def get_orgs(user: SuperUser) -> dict[str, Any]:
    return admin_mod.listar_orgs(_require_postgres())


@app.post("/v1/orgs", status_code=status.HTTP_201_CREATED)
def post_org(body: OrgIn, user: SuperUser) -> dict[str, Any]:
    try:
        return admin_mod.crear_org(_require_postgres(), slug=body.slug, name=body.name)
    except admin_mod.ErrorDeDatos as exc:
        raise _datos(exc) from exc


@app.post("/v1/orgs/{org_slug}/demo")
def post_demo(org_slug: str, user: SuperUser) -> dict[str, Any]:
    """Crea (o devuelve) el rancho demo de una cuenta real. Idempotente."""
    try:
        return demo_mod.asegurar_demo(_require_postgres(), org_slug=org_slug)
    except admin_mod.ErrorDeDatos as exc:
        raise _datos(exc) from exc


@app.delete("/v1/orgs/{org_slug}/demo")
def delete_demo(org_slug: str, user: SuperUser) -> dict[str, Any]:
    """Borra el rancho demo de una cuenta con todo su contenido.

    Se niega si alguna estacion del demo tiene pesajes que no son de demo, o
    si el demo tiene usuarios propios. La respuesta cuenta lo borrado.
    """
    try:
        return demo_mod.purgar_demo(_require_postgres(), org_slug=org_slug)
    except admin_mod.ErrorDeDatos as exc:
        raise _datos(exc) from exc


@app.post("/v1/orgs/{org_slug}/ranches", status_code=status.HTTP_201_CREATED)
def post_ranch(org_slug: str, body: RanchIn, user: SuperUser) -> dict[str, Any]:
    try:
        return admin_mod.crear_rancho(
            _require_postgres(), org_slug=org_slug, slug=body.slug, name=body.name
        )
    except admin_mod.ErrorDeDatos as exc:
        raise _datos(exc) from exc


@app.put("/v1/devices/{device_id}")
def put_device(device_id: str, body: DeviceIn, user: SuperUser) -> dict[str, Any]:
    """Registra o mueve una estacion.

    La respuesta dice cuantas lecturas cambiaron de dueno. Mover una estacion
    arrastra toda su historia, y hacerlo en silencio seria cambiarle los datos a
    alguien sin avisarle.
    """
    try:
        return admin_mod.asignar_estacion(
            _require_postgres(), device_id=device_id, org_slug=body.org, ranch_slug=body.ranch
        )
    except admin_mod.ErrorDeDatos as exc:
        raise _datos(exc) from exc


@app.get("/v1/users")
def get_users(user: SuperUser) -> dict[str, Any]:
    return {"users": admin_mod.listar_usuarios(_require_postgres())}


@app.post("/v1/users", status_code=status.HTTP_201_CREATED)
def post_user(body: UserIn, user: SuperUser) -> dict[str, Any]:
    """Alta idempotente por correo. Sin contrasena: se entra por Google."""
    dsn = _require_postgres()
    try:
        create_user(
            dsn,
            email=body.email,
            full_name=body.full_name,
            org_slug=body.org,
            is_superuser=body.is_superuser,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {"email": body.email, "org": body.org, "is_superuser": body.is_superuser}


@app.delete("/v1/users/{email}")
def delete_user(email: str, user: SuperUser) -> dict[str, Any]:
    """Desactiva y revoca sus llaves. Nunca borra la fila."""
    if email == user.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes desactivar tu propia cuenta",
        )
    try:
        return admin_mod.desactivar_usuario(_require_postgres(), email=email)
    except admin_mod.ErrorDeDatos as exc:
        raise _datos(exc) from exc


def main() -> None:
    import uvicorn

    uvicorn.run(
        "fierro_api.main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
    )




# ---------------------------------------------------------------------------
# Asistente "Preguntale a tu hato" (#110)
# ---------------------------------------------------------------------------

# Tope de pesajes que lee una pregunta: 25 paginas de 200, como el panel.
ASISTENTE_MAX_PESAJES = 5000
cupo_asistente = asistente.Cupo(limite=settings.asistente_limite_diario)


class _DatosHato:
    """Pesajes y fichas de UNA organizacion, leidos solo si Claude los pide."""

    def __init__(self, org: str | None) -> None:
        self.org = org
        self.lecturas = store.list_readings(limit=ASISTENTE_MAX_PESAJES + 1, org_slug=org)
        self.truncado = len(self.lecturas) > ASISTENTE_MAX_PESAJES
        self.lecturas = self.lecturas[:ASISTENTE_MAX_PESAJES]
        # SQLite es el laboratorio sin fichas: el hato sale solo de los pesajes.
        self.fichas = animals_mod.list_animals(settings.dsn, org_slug=org) if settings.dsn else []

    def bitacora(self, tag_id: str) -> list[dict[str, Any]]:
        if not (settings.dsn and self.org):
            return []
        return journal.list_entries(settings.dsn, org=self.org, tag=tag_id, limit=10, before=None)

    def diario(
        self, *, texto: str | None, tag_id: str | None, desde: date | None, hasta: date | None
    ) -> list[dict[str, Any]]:
        if not (settings.dsn and self.org):
            return []
        return journal.for_assistant(
            settings.dsn, org=self.org, query=texto, tag=tag_id, desde=desde, hasta=hasta,
            limit=asistente.MAX_ENTRADAS_DIARIO,
        )

    def dinero(self, tag_id: str) -> dict[str, Any] | None:
        """Las mismas cifras que `GET /v1/animals/{tag_id}/dinero`, con su fuente."""
        if not (settings.dsn and self.org):
            return None
        try:
            return cuentas.estado_animal(
                tag_id, _hoy(), _todas_las_lecturas(self.org, tag_id),
                dinero.list_movements(settings.dsn, org=self.org),
                _hato_cuentas(settings.dsn, self.org),
            )
        except ValueError as exc:
            return {"error": str(exc)}


def _cliente_claude() -> Any:
    """La clave vive solo aqui, del lado del servidor."""
    if not settings.anthropic_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El asistente no está disponible: falta configurar ANTHROPIC_API_KEY en la API.",
        )
    import anthropic

    return anthropic.Anthropic(api_key=settings.anthropic_api_key, timeout=90.0)


@app.post("/v1/asistente")
def preguntar(
    body: PreguntaIn, user: CurrentUser, org: str | None = Query(default=None)
) -> dict[str, Any]:
    """Contesta con herramientas de solo lectura sobre el hato de la sesion."""
    # En laboratorio (SQLite) no hay organizaciones; en Postgres se acota
    # siempre a una, y el superusuario tiene que decir cual.
    alcance = _write_scope(user, org) if settings.dsn else None
    cliente = _cliente_claude()
    import anthropic

    try:
        cupo_asistente.tomar(alcance or "laboratorio", datetime.now(UTC).date())
        return asistente.responder(
            cliente,
            pregunta=body.pregunta.strip(),
            previos=[t.model_dump() for t in body.previos],
            cargar=lambda: _DatosHato(alcance),
        )
    except asistente.CupoAgotado as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except asistente.AsistenteNoDisponible as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    except anthropic.APIStatusError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                f"El asistente no pudo contestar ({exc.status_code}). "
                "Intenta de nuevo en un momento."
            ),
        ) from exc
    except anthropic.APIConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El asistente no pudo conectarse. Revisa tu conexión e intenta de nuevo.",
        ) from exc


def client_ip(request: Request) -> str:
    """IP del cliente para el limite de la lista de espera (#74).

    La URL de Cloud Run es publica, asi que cualquier encabezado que mande el
    cliente se puede inventar. Dos fuentes confiables:

    1. Si llega por Vercel, el middleware (`apps/web/middleware.js`) pone la IP
       real en `x-fierro-client-ip` junto con `x-fierro-edge` = secreto
       compartido. Sin el secreto correcto ese encabezado se ignora.
    2. Si no, la ultima entrada de `X-Forwarded-For`, que la agrega el frente
       de Google con la IP que se conecto: el cliente no la controla.
    """
    secreto = settings.edge_secret
    if secreto and hmac.compare_digest(request.headers.get("x-fierro-edge", ""), secreto):
        ip = request.headers.get("x-fierro-client-ip", "").strip()
        if ip:
            return ip
    reenviado = [x.strip() for x in request.headers.get("x-forwarded-for", "").split(",")]
    if reenviado and reenviado[-1]:
        return reenviado[-1]
    return request.client.host if request.client else "desconocido"


@app.post("/v1/waitlist", status_code=202)
def join_waitlist(body: WaitlistIn, request: Request) -> dict[str, bool]:
    # Sin secreto del borde no hay limite por cliente: todo lo que llega por
    # Vercel compartiria la IP de salida de Vercel y 5 intentos por hora
    # bloquearian a todos. Queda el cupo global hasta configurar el secreto.
    cliente = (
        waitlist.client_key(client_ip(request), settings.edge_secret)
        if settings.edge_secret
        else None
    )
    try:
        waitlist.register(_require_postgres(), name=body.name, email=body.email,
                          stations=body.stations, client=cliente)
    except waitlist.TooManyFromClient as exc:
        raise HTTPException(429, "Inténtalo más tarde.", headers={"Retry-After": "3600"}) from exc
    except waitlist.WaitlistFull as exc:
        raise HTTPException(429, "Inténtalo más tarde.", headers={"Retry-After": "3600"}) from exc
    return {"accepted": True}


@app.get("/v1/admin/waitlist")
def get_waitlist(user: SuperUser, before: int | None = Query(default=None, ge=1),
                 limit: int = Query(default=20, ge=1, le=100)) -> dict[str, Any]:
    entries = waitlist.list_entries(_require_postgres(), before, limit)
    return {"entries": entries, "next_cursor": entries[-1]["id"] if len(entries) == limit else None}


if __name__ == "__main__":
    main()
