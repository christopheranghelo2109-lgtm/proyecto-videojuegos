"""Actualiza la comparativa con predicciones por reseña y conserva el test justo."""
import csv
from pathlib import Path

from .actualizar_set_oro import RAIZ, leer, guardar, actualizar

MODELOS = {"TF-IDF": "tfidf", "MLP": "mlp", "Transformer": "transformer", "LLM": "llm"}
VALIDAS = {"positiva", "negativa", "neutra"}


def indice(filas, columna):
    salida = {}
    for f in filas:
        clave = f["reseña_id"]
        if clave in salida:
            raise ValueError("Identificador duplicado: " + clave)
        salida[clave] = f[columna]
    return salida


def medir(ids, pred, referencia):
    if not ids or any(pred.get(i) not in VALIDAS or referencia.get(i) not in VALIDAS for i in ids):
        raise ValueError("Faltan predicciones o referencias válidas.")
    n = len(ids)
    aciertos = sum(pred[i] == referencia[i] for i in ids)
    no_neutras = [i for i in ids if pred[i] != "neutra"]
    aciertos_sin = sum(pred[i] == referencia[i] for i in no_neutras)
    return dict(n=str(n), accuracy=str(round(aciertos / n, 4)),
                accuracy_sin_neutra=str(round(aciertos_sin / len(no_neutras), 4)) if no_neutras else "",
                n_sin_neutra=str(len(no_neutras)), predicciones_neutra=str(n - len(no_neutras)))


def refrescar(raiz=RAIZ):
    datos, modelos = raiz / "datos", raiz / "modelos"
    reseñas, _ = leer(datos / "reseñas.csv")
    ref = indice(reseñas, "sentimiento")
    clasicos, _ = leer(modelos / "predicciones_muestra_clasicos.csv")
    oro, _ = leer(modelos / "predicciones_set_oro_clasicos.csv")
    trampas_ruta = modelos / "predicciones_trampas_clasicos.csv"
    if not trampas_ruta.exists():
        trampas_ruta = modelos / "predicciones_trampas_b.csv"
    trampas, _ = leer(trampas_ruta)
    llm, _ = leer(datos / "predicciones_llm.csv")
    test, _ = leer(datos / "test_ids.csv")
    ids_test = {f["reseña_id"] for f in test}
    llm_grupos = {g: [f for f in llm if f["fuente"] == g] for g in ("test", "set_oro", "trampas")}
    ref_trampas, _ = leer(datos / "trampas.csv")
    ref_trampas = indice(ref_trampas, "sentimiento_real")
    tablas, campos_tabla = leer(datos / "tabla_comparativa.csv")
    detalle, campos_detalle = leer(modelos / "tabla_comparativa_detalle.csv")
    for c in ("accuracy_test_justo", "n_test_justo", "aciertos_trampas_de_10"):
        if c not in campos_tabla:
            campos_tabla.append(c)

    pred = {}
    for grupo, filas in (("muestra", clasicos), ("oro", oro), ("trampas", trampas)):
        pred[grupo] = {m: indice(filas, k) for m, k in MODELOS.items() if m != "LLM"}
    for grupo, fuente in (("muestra", "test"), ("oro", "set_oro"), ("trampas", "trampas")):
        pred[grupo]["LLM"] = indice(llm_grupos[fuente], "sentimiento_llm")

    muestra = set(pred["muestra"]["TF-IDF"])
    if any(set(p) != muestra for p in pred["muestra"].values()):
        raise ValueError("Los modelos no tienen la misma muestra.")
    justo = muestra & ids_test
    oro_ids = set(pred["oro"]["TF-IDF"])
    trampas_ids = set(ref_trampas)
    grupos = [
        ("muestra", muestra, ref, "muestra_estratificada_320", "sentimiento original"),
        ("muestra", justo, ref, "test_justo", "sentimiento original; intersección con test_ids"),
        ("oro", oro_ids, ref, "set_oro_30", "sentimiento original (reseñas.csv)"),
        ("trampas", trampas_ids, ref_trampas, "trampas_10", "sentimiento_real (trampas.csv)"),
    ]
    for grupo, ids, referencia, conjunto, nombre_ref in grupos:
        for modelo in MODELOS:
            met = medir(ids, pred[grupo][modelo], referencia)
            fila = next(f for f in tablas if f["modelo"] == modelo)
            if conjunto == "muestra_estratificada_320":
                fila.update(accuracy_muestra_estratificada=met["accuracy"],
                            n_muestra_estratificada=met["n"],
                            predicciones_neutra_muestra=met["predicciones_neutra"],
                            accuracy_sin_neutra_muestra=met["accuracy_sin_neutra"])
                if modelo == "LLM":
                    fila["fuente"] = "datos/predicciones_llm.csv; datos/reseñas.csv"
                    fila["notas"] = "Gemini; neutra cuenta como error. Test justo: intersección con test_ids."
            elif conjunto == "test_justo":
                fila.update(accuracy_test_justo=met["accuracy"], n_test_justo=met["n"])
            elif conjunto == "set_oro_30":
                fila["accuracy_set_oro_original"] = met["accuracy"]
            else:
                fila["accuracy_trampas"] = met["accuracy"]
                fila["aciertos_trampas_de_10"] = str(sum(pred[grupo][modelo][i] == referencia[i] for i in ids))
            candidatas = [f for f in detalle if f["conjunto"] == conjunto
                          and f["modelo"] == modelo and "etiqueta_final" not in f["referencia"]]
            if candidatas:
                destino = candidatas[0]
            else:
                destino = {k: "" for k in campos_detalle}
                detalle.append(destino)
            destino.update(conjunto=conjunto, referencia=nombre_ref, modelo=modelo, **met,
                           fuente="predicciones por reseña; datos del proyecto", estado="medido", nota="")
    llm_fila = next(f for f in tablas if f["modelo"] == "LLM")
    extra = next((f for f in tablas if f["modelo"].startswith("LLM (sin neutras")), None)
    if extra is not None:
        extra.update(accuracy_muestra_estratificada=llm_fila["accuracy_sin_neutra_muestra"],
                     accuracy_sin_neutra_muestra=llm_fila["accuracy_sin_neutra_muestra"],
                     predicciones_neutra_muestra=llm_fila["predicciones_neutra_muestra"],
                     n_muestra_estratificada=str(len(muestra) - int(llm_fila["predicciones_neutra_muestra"])),
                     fuente="datos/predicciones_llm.csv", notas="Referencia sin predicciones neutras.")
    guardar(datos / "tabla_comparativa.csv", tablas, campos_tabla)
    guardar(modelos / "tabla_comparativa_detalle.csv", detalle, campos_detalle)
    votos, _ = leer(datos / "set_oro.csv")
    if votos and all(f.get("etiqueta_" + p, "").strip().lower() in VALIDAS for f in votos for p in "ABC"):
        actualizar(raiz)


if __name__ == "__main__":
    refrescar()
