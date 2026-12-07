import pandas as pd

from src.auditoria.alertas import generar_alertas
from src.auditoria.outliers import alertas_outliers_partido
from src.evaluacion.metricas import evaluar_deteccion
from src.simulacion.generar_anomalias import (
    seleccionar_actas_limpias,
    generar_trasvases,
    inyectar_trasvases,
)

RUTA_ORIGINAL = "data/raw/actas_eg_2019.xlsx"
UMBRALES = [2.5, 3.5, 5.0, 7.0]
CANTIDAD = 300
SEMILLA = 42


def main():
    original = pd.read_excel(RUTA_ORIGINAL, sheet_name="Data")

    alertas_arit = generar_alertas(original)
    limpias = seleccionar_actas_limpias(original)

    for umbral in UMBRALES:
        a_orig = alertas_outliers_partido(original, umbral=umbral)

        # Limpias para ESTE umbral: sin alerta aritmética ni outlier
        candidatas = limpias.difference(
            pd.Index(a_orig["Fila"].unique())
        )

        trasvases = generar_trasvases(
            original, candidatas, CANTIDAD, 0.2, 0.5, SEMILLA
        )
        sintetico, registro = inyectar_trasvases(original, trasvases)
        registro = registro.drop_duplicates("Fila")

        a_sint = alertas_outliers_partido(sintetico, umbral=umbral)

        pre = pd.concat([alertas_arit[["Fila"]], a_orig[["Fila"]]])
        r = evaluar_deteccion(pre, a_sint, registro, len(original))

        p = r["Precisión"]
        rc = r["Recall"]
        p_txt = "n/d" if p is None else f"{p:.3f}"
        rc_txt = "n/d" if rc is None else f"{rc:.3f}"

        print(f"umbral {umbral}: candidatas {len(candidatas)} "
              f"VP {r['VP']} FN {r['FN']} FP {r['FP']} "
              f"precisión {p_txt} recall {rc_txt} "
              f"(preexistentes {r['Preexistentes excluidas']})")

    print()
    print("Nota: trasvases sintéticos plantados por el equipo; "
          "no son evidencia sobre irregularidades reales.")


if __name__ == "__main__":
    main()