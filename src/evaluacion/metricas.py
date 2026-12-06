def evaluar_deteccion(alertas_originales, alertas_sinteticas, registro,
                      total_actas):
    """
    Mide si el sistema detectó las anomalías plantadas en el dataset
    sintético, con criterio "acta detectada sí/no".

    - Positivos: actas del `registro` (las plantadas).
    - Preexistentes: actas que ya tenían alerta en el original. Se
      excluyen de la matriz de confusión y se reportan aparte.
    - VP: plantadas con alguna alerta en el sintético.
    - FN: plantadas sin alerta.
    - FP: actas con alerta en el sintético que ni fueron plantadas ni
      eran preexistentes.
    - VN: el resto de las actas evaluadas.

    Una acta con varias alertas cuenta una sola vez. Precisión y recall
    valen None cuando su denominador es 0 (no están definidos).

    Se rechaza (ValueError) una acta plantada que ya tenía alerta en el
    original, porque invalidaría el experimento.

    Los resultados miden si el sistema encuentra lo que nosotros
    plantamos; no son evidencia sobre irregularidades reales.
    """

    preexistentes = set(alertas_originales["Fila"])
    plantadas = set(registro["Fila"])
    con_alerta = set(alertas_sinteticas["Fila"])

    solapadas = plantadas & preexistentes

    if solapadas:
        raise ValueError(
            f"{len(solapadas)} actas plantadas ya tenían alertas en el "
            f"original; el experimento no sería válido."
        )

    # Las preexistentes quedan fuera de la matriz
    alertadas_nuevas = con_alerta - preexistentes

    vp = len(plantadas & alertadas_nuevas)
    fn = len(plantadas - alertadas_nuevas)
    fp = len(alertadas_nuevas - plantadas)

    evaluadas = total_actas - len(preexistentes)
    vn = evaluadas - vp - fn - fp

    precision = vp / (vp + fp) if (vp + fp) > 0 else None
    recall = vp / (vp + fn) if (vp + fn) > 0 else None

    return {
        "Actas totales": total_actas,
        "Preexistentes excluidas": len(preexistentes),
        "Actas evaluadas": evaluadas,
        "Positivos": len(plantadas),
        "VP": vp,
        "FP": fp,
        "FN": fn,
        "VN": vn,
        "Precisión": precision,
        "Recall": recall,
    }