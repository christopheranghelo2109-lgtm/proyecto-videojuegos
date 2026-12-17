"""Asesor con restricciones verificables sobre el catálogo. El modelo solo ordena IDs."""
import json
import re
import time
import unicodedata
from collections import OrderedDict
from pathlib import Path
from threading import Lock

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
CAMBIO_REFERENCIA = 6.96
_cache_ids = OrderedDict()
_lock_modelo = Lock()


def _seleccionar(modelo, mensaje, config, cliente, ids):
    # Una única llamada simultánea evita duplicados en consultas idénticas.
    clave = (modelo, mensaje)
    with _lock_modelo:
        guardado = _cache_ids.get(clave)
        if guardado and time.monotonic() - guardado[0] < 300:
            _cache_ids.move_to_end(clave)
            return list(guardado[1])
        respuesta = cliente().models.generate_content(model=modelo, contents=mensaje, config=config)
        seleccion = json.loads(respuesta.text)["ids"]
        if not isinstance(seleccion, list) or any(not isinstance(i, str) or i not in ids for i in seleccion):
            raise ValueError("IDs inválidos")
        seleccion = list(dict.fromkeys(seleccion))[:3]
        _cache_ids[clave] = (time.monotonic(), seleccion)
        _cache_ids.move_to_end(clave)
        while len(_cache_ids) > 128:
            _cache_ids.popitem(last=False)
        return list(seleccion)


def normalizar(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower())
                   if unicodedata.category(c) != "Mn")


PLATAFORMAS = {
    "pc": {"Windows", "Mac", "Linux"}, "computadora": {"Windows", "Mac", "Linux"},
    "windows": {"Windows"}, "mac": {"Mac"}, "linux": {"Linux"},
    "ps5": {"PS5"}, "ps4": {"PS4"}, "playstation": {"PS4", "PS5"},
    "xbox": {"Xbox"}, "switch": {"Switch"}, "nintendo": {"Switch"},
    "movil": {"Móvil"}, "mobile": {"Móvil"}, "celular": {"Móvil"},
    "vr": {"VR"},
}
GENEROS = {"accion": "Acción", "aventura": "Aventura", "adventure": "Aventura",
           "casual": "Casual", "estrategia": "Estrategia", "strategy": "Estrategia",
           "indie": "Indie", "rol": "Rol", "rpg": "Rol", "simulador": "Simuladores",
           "simuladores": "Simuladores", "simulation": "Simuladores",
           "terror": "Terror", "horror": "Terror", "deportes": "Deportes",
           "shooter": "Disparos", "disparos": "Disparos"}
MULTI = r"\b(?:multijugador|multiplayer|cooperativo|cooperativa|co.?op|con amigos|pvp)\b"
NEG = r"\b(?:no quiero|no busco|no me gusta|sin|excepto|evitar|without|no)\b"
REINICIO = r"[,;.!?]|\b(?:pero|quiero|busco|para|for|con)\b"
RUIDO = set("algo algun alguna algunos algunas juego juegos videojuego videojuegos de del el la los las "
            "un una unos unas me mi mis hijo hija nino nina persona alguien tiene para por con "
            "quiero busco quisiera deseo que sea sean sea solo solamente modo de tipo en "
            "a anos ano edad entre hasta maximo menos gratuito gratuitos gratuita gratis free "
            "game games for on the a an please want to of and or o y ni videojuegos videojuegos "
            "recomienda recomendar recomendame favor por favor usd us dolares dolar dollar dollars "
            "bs bolivianos solo mas mayores menor menores de than under llamado titulado called".split())


def _negativo(p, pos):
    marcas = list(re.finditer(NEG + "|" + REINICIO, p[:pos]))
    return bool(marcas and re.fullmatch(NEG, marcas[-1].group()))


def interpretar(pedido, catalogo=()):
    if not isinstance(pedido, str) or not pedido.strip() or len(pedido) > 2000:
        raise ValueError("Escribe una consulta de hasta 2000 caracteres.")
    p = normalizar(pedido)
    if re.search(r"\b(?:no quiero|no busco|sin)\b[^,;.!?]*\bcon\b", re.sub(r"\by con\b", ", con", p)):
        raise ValueError("Aclara qué condiciones quieres excluir y cuáles incluir.")
    ids, excl_ids = set(), set()
    # Los títulos se reconocen completos antes de interpretar palabras de su interior.
    for juego in sorted(catalogo, key=lambda j: len(j["titulo"]), reverse=True):
        titulo = normalizar(juego["titulo"]).strip()
        if not titulo:
            continue
        for m in list(re.finditer(r"(?<!\w)" + re.escape(titulo) + r"(?!\w)", p)):
            (excl_ids if _negativo(p, m.start()) else ids).add(juego["juego_id"])
            p = p[:m.start()] + " " * (m.end() - m.start()) + p[m.end():]
    if re.search(r"\b(?:mayores de|menores de|under|between|entre)\s*\d", p):
        raise ValueError("Indica una edad concreta para verificar la clasificación.")
    if re.search(r"\b(?:online|en linea|sin internet|offline)\b", p):
        raise ValueError("El catálogo no distingue conexión a internet. Indica si buscas multijugador.")
    if re.search(r"\b(?:no quiero|no busco)\s+(?:juegos?\s+)?para\b|(?<!\w)-\s*\d", p):
        raise ValueError("Aclara la restricción negativa o el valor indicado.")
    edades = [int(x) for x in re.findall(r"\b(\d{1,3})\s*anos?\b", p)]
    if len(set(edades)) > 1 or any(e > 120 for e in edades):
        raise ValueError("Indica una sola edad válida.")
    edad = edades[0] if edades else None
    montos = []
    patron = r"(?:\b(\d+(?:[.,]\d+)?)\s*(usd|dolares?|dollars?|bs|bolivianos)\b|(?:us\$|\$)\s*(\d+(?:[.,]\d+)?))"
    for m in re.finditer(patron, p):
        numero = float((m.group(1) or m.group(3)).replace(",", "."))
        moneda = m.group(2) or "usd"
        montos.append(numero / CAMBIO_REFERENCIA if moneda in ("bs", "bolivianos") else numero)
    if len(montos) > 1:
        raise ValueError("Indica un solo presupuesto y su moneda.")
    gratis = bool(re.search(r"\b(?:gratis|gratuito|gratuitos|gratuita|free)\b", p))
    if gratis and montos and montos[0] < 0:
        raise ValueError("Presupuesto inválido.")
    limite = 0 if gratis else montos[0] if montos else None
    if re.search(r"\b(?:maximo|menos de|hasta)\s*\d", p) and not montos and edad is None:
        raise ValueError("Indica la moneda del presupuesto.")

    def negativo(pos):
        return _negativo(p, pos)

    for m in re.finditer(patron + r"|\b(?:gratis|gratuito|gratuitos|gratuita|free|\d{1,3}\s*anos?)\b", p):
        if negativo(m.start()):
            raise ValueError("Aclara las restricciones de precio o edad negadas.")

    plataformas, excl_plat, generos, excl_gen = [], set(), set(), set()
    restos = p
    for palabra, valores in sorted(PLATAFORMAS.items(), key=lambda x: -len(x[0])):
        for m in re.finditer(r"\b" + re.escape(palabra) + r"\b", p):
            if negativo(m.start()):
                excl_plat.update(valores)
            else:
                plataformas.append(valores)
        restos = re.sub(r"\b" + re.escape(palabra) + r"\b", " ", restos)
    for palabra, genero in GENEROS.items():
        for m in re.finditer(r"\b" + re.escape(palabra) + r"\b", p):
            (excl_gen if negativo(m.start()) else generos).add(genero)
        restos = re.sub(r"\b" + re.escape(palabra) + r"\b", " ", restos)
    multi = {not negativo(m.start()) for m in re.finditer(MULTI, p)}
    restos = re.sub(MULTI, " ", restos)
    restos = re.sub(patron, " ", restos)
    restos = re.sub(r"\b\d{1,3}\s*anos?\b", " ", restos)
    restos = re.sub(NEG + "|" + REINICIO, " ", restos)
    tokens = set(re.findall(r"[a-z0-9]+", restos))
    if tokens - RUIDO:
        raise ValueError("No pude verificar todas las condiciones. Indica género, plataforma, edad y presupuesto.")
    if len(multi) > 1 or generos & excl_gen or ids & excl_ids:
        raise ValueError("Hay condiciones contradictorias. Aclara los filtros.")
    if len(plataformas) > 1 and not set.intersection(*plataformas):
        raise ValueError("Indica una plataforma o aclara cuál prefieres.")
    if not any((plataformas, excl_plat, generos, excl_gen, multi, ids, excl_ids, edad is not None, limite is not None)):
        raise ValueError("Indica al menos una condición verificable.")
    return dict(plataformas=set.intersection(*plataformas) if plataformas else set(),
                excl_plat=excl_plat, generos=generos, excl_gen=excl_gen,
                multi=next(iter(multi)) if multi else None, edad=edad, maximo=limite,
                ids=ids, excl_ids=excl_ids)


def cargar_catalogo(ruta=RAIZ / "datos/juegos.csv"):
    df = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    campos = {"juego_id", "titulo", "genero", "plataforma", "precio", "edad_minima", "multijugador"}
    if not campos <= set(df.columns):
        raise ValueError("El catálogo tiene columnas faltantes.")
    if df["juego_id"].eq("").any() or df["juego_id"].duplicated().any():
        raise ValueError("El catálogo contiene identificadores vacíos o duplicados.")
    for col in ("precio", "edad_minima"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    # Un precio desconocido nunca se convierte en gratis.
    if (df["precio"].isna() | (df["precio"] < 0) | ~df["precio"].map(lambda x: float("-inf") < x < float("inf"))).any():
        raise ValueError("Hay precios inválidos en el catálogo.")
    if (df["edad_minima"].isna() | (df["edad_minima"] < 0) | (df["edad_minima"] % 1 != 0)).any():
        raise ValueError("Hay edades inválidas en el catálogo.")
    valores = df["multijugador"].str.strip().str.lower()
    if not valores.isin(["true", "false", "1", "0", "si", "sí", "no"]).all():
        raise ValueError("Hay valores de multijugador inválidos.")
    df["multijugador"] = valores.isin(["true", "1", "si", "sí"])
    return df.to_dict("records")


def filtrar(catalogo, f):
    salida = []
    for j in catalogo:
        if (f["ids"] and j["juego_id"] not in f["ids"]) or j["juego_id"] in f["excl_ids"]:
            continue
        ps, gs = set(j["plataforma"].split(";")), set(j["genero"].split(";"))
        if f["plataformas"] and not ps & f["plataformas"]:
            continue
        if ps & f["excl_plat"] or gs & f["excl_gen"]:
            continue
        if f["generos"] and not f["generos"] <= gs:
            continue
        if f["maximo"] is not None and j["precio"] > f["maximo"] + 1e-9:
            continue
        if f["edad"] is not None and not 0 < j["edad_minima"] <= f["edad"]:
            continue
        if f["multi"] is not None and j["multijugador"] != f["multi"]:
            continue
        salida.append(j)
    return salida


def recomendar(pedido, usuario_id=None, usar_llm=True):
    catalogo = cargar_catalogo()
    filtros = interpretar(pedido, catalogo)
    opciones = filtrar(catalogo, filtros)
    if not opciones:
        return []
    from src import perfiles
    perfiles._datos()
    fichas = {j["juego_id"]: j for j in opciones}
    perfil = perfiles.perfil_usuario(usuario_id) if usuario_id else None
    favoritos = set(perfil["generos_favoritos"]) if perfil else set()
    evita = set(perfil["no_soporta"]) if perfil else set()
    def puntuacion(j):
        p = perfiles.perfil_juego(j["juego_id"])
        return (-len(set(p["quejas"]) & evita) if p else 0,
                bool(set(j["genero"].split(";")) & favoritos),
                p["pct_positivas"] if p and p["pct_positivas"] is not None else -1, j["titulo"])
    opciones.sort(key=puntuacion, reverse=True)
    ids = [j["juego_id"] for j in opciones[:15]]
    fuente = "Selección local"
    if usar_llm:
        try:
            from src.analista import cliente, MODELOS, types
            esquema = {"type": "OBJECT", "properties": {"ids": {"type": "ARRAY",
                "items": {"type": "STRING", "enum": ids}}}, "required": ["ids"]}
            config = types.GenerateContentConfig(
                system_instruction="Ordena hasta tres IDs de los candidatos según los filtros. Devuelve solo el JSON solicitado.",
                temperature=0, max_output_tokens=512, response_mime_type="application/json", response_schema=esquema)
            mensaje = json.dumps({"perfil": perfil, "candidatos": [{k: fichas[i][k] for k in
                ("juego_id", "titulo", "genero", "plataforma", "precio", "edad_minima", "multijugador")}
                for i in ids]}, ensure_ascii=False)
            ids = _seleccionar(MODELOS[0], mensaje, config, cliente, ids)
            fuente = "Selección Gemini"
        except Exception:
            # Un fallo de servicio permite la selección local de candidatos ya validados.
            fuente = "Selección local (Gemini no disponible)"
    salida = []
    for i in ids[:3]:
        j = fichas[i]
        edad = f'{int(j["edad_minima"])}+' if j["edad_minima"] else "sin clasificación"
        razon = f'{fuente}. {j["genero"]}. {j["plataforma"]}. US$ {j["precio"]:.2f}. Edad {edad}.'
        salida.append({"juego_id": i, "titulo": j["titulo"], "razon": razon})
    return salida
