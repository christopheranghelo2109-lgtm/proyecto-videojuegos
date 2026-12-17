"""
src/perfiles.py · Perfiles de juegos y usuarios (Persona A)

Funciones del contrato:
    perfil_juego(juego_id: str)     -> {titulo, pct_positivas, elogios, quejas, resumen, n_reseñas}
    perfil_usuario(usuario_id: str) -> {generos_favoritos, valora, no_soporta, n_reseñas}

No llama a Gemini: solo resume datos/reseñas_analizadas.csv con pandas.
Lee datos/juegos.csv y datos/reseñas_analizadas.csv la primera vez que se usan.
"""
import os
from collections import Counter

import pandas as pd

RUTA_DATOS = os.environ.get('RUTA_DATOS', 'datos')

juegos = None
analizadas = None


def cargar(juegos_df=None, analizadas_df=None):
    """Carga los datos (desde los CSV o desde DataFrames ya cargados). Llamarla de nuevo los actualiza."""
    global juegos, analizadas
    nuevos_juegos = juegos_df.copy() if juegos_df is not None else pd.read_csv(os.path.join(RUTA_DATOS, 'juegos.csv'))
    nuevas_analizadas = (analizadas_df.copy() if analizadas_df is not None
                  else pd.read_csv(os.path.join(RUTA_DATOS, 'reseñas_analizadas.csv')))
    for df, cols in [(nuevos_juegos, ['juego_id']), (nuevas_analizadas, ['juego_id', 'usuario_id'])]:
        for c in cols:
            if df[c].isna().any():
                raise ValueError('Hay identificadores vacíos en los perfiles')
            df[c] = df[c].astype(str)                   # ids siempre como texto
    if nuevos_juegos['juego_id'].duplicated().any():
        raise ValueError('Hay juegos duplicados en el catálogo')
    # Un precio desconocido permanece desconocido. Nunca equivale a un juego gratis.
    nuevos_juegos['precio'] = pd.to_numeric(nuevos_juegos['precio'], errors='coerce')
    nuevos_juegos.loc[~nuevos_juegos['precio'].between(0, float('inf'), inclusive='left'), 'precio'] = float('nan')
    nuevos_juegos['edad_minima'] = pd.to_numeric(nuevos_juegos['edad_minima'], errors='coerce').fillna(0).astype(int)
    valores = nuevos_juegos['multijugador'].astype(str).str.strip().str.lower()
    if not valores.isin(['true', 'false', '1', '0', 'si', 'sí', 'no']).all():
        raise ValueError('Hay valores de multijugador desconocidos')
    nuevos_juegos['multijugador'] = valores.isin(['true', '1', 'si', 'sí'])
    juegos, analizadas = nuevos_juegos, nuevas_analizadas


def _datos():
    if juegos is None or analizadas is None:
        cargar()


def _top(columna, n=3):
    """Las n categorías más repetidas (sin 'otro', que no informa nada)."""
    c = Counter(x for v in columna.dropna() for parte in str(v).split(';')
                if (x := parte.strip()) and x != 'otro')
    return [k for k, _ in c.most_common(n)]


def perfil_juego(juego_id: str) -> dict:
    """Ficha de un juego armada con sus reseñas analizadas. None si el juego no existe."""
    _datos()
    j = juegos[juegos['juego_id'] == str(juego_id)]
    if j.empty:
        return None
    titulo = j.iloc[0]['titulo']
    r = analizadas[analizadas['juego_id'] == str(juego_id)]
    if r.empty:
        return {'titulo': titulo, 'pct_positivas': None, 'elogios': [], 'quejas': [],
                'resumen': 'Sin reseñas todavía.', 'n_reseñas': 0}
    pct = round(float((r['sentimiento'] == 'positiva').mean() * 100), 1)
    elogios, quejas = _top(r['aspectos']), _top(r['quejas'])
    resumen = f'{pct}% de {len(r)} reseñas son positivas.'
    if elogios:
        resumen += f' Destacan: {", ".join(elogios)}.'
    if quejas:
        resumen += f' Quejas: {", ".join(quejas)}.'
    return {'titulo': titulo, 'pct_positivas': pct, 'elogios': elogios, 'quejas': quejas,
            'resumen': resumen, 'n_reseñas': int(len(r))}


def perfil_usuario(usuario_id: str) -> dict:
    """Gustos de un usuario según lo que escribió en sus reseñas."""
    _datos()
    r = analizadas[analizadas['usuario_id'] == str(usuario_id)].merge(
        juegos[['juego_id', 'genero']], on='juego_id', how='left')
    if r.empty:
        return {'generos_favoritos': [], 'valora': [], 'no_soporta': [], 'n_reseñas': 0}
    positivas = r[r['sentimiento'] == 'positiva']
    generos = positivas['genero'].dropna().astype(str).str.split(';').explode()   # un juego puede tener varios géneros
    return {'generos_favoritos': list(generos.value_counts().index[:3]),
            'valora': _top(r['aspectos']),
            'no_soporta': _top(r['quejas']),
            'n_reseñas': int(len(r))}
