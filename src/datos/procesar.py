from pathlib import Path

from src.datos.cargar import cargar_actas
from src.datos.limpiar import limpiar_actas
from src.auditoria.validaciones import detectar_valores_no_numericos
from src.auditoria.alertas import generar_alertas

RUTA_ORIGINAL = Path("data/raw/actas_eg_2019.xlsx")
CARPETA_SALIDA = Path("data/processed")


def main():
    """
    Carga el Excel oficial, valida el dato crudo, lo limpia y guarda
    el resultado en data/processed. El original solo se lee.
    """

    crudo = cargar_actas(RUTA_ORIGINAL)

    no_numericos = detectar_valores_no_numericos(crudo)
    print(f"Valores no numéricos en el dato crudo: {len(no_numericos)}")

    limpio = limpiar_actas(crudo)

    CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)
    limpio.to_csv(
        CARPETA_SALIDA / "actas_limpias.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(f"Filas: {len(limpio)}  Columnas: {limpio.shape[1]}")
    print(f"Alertas aritméticas: {len(generar_alertas(limpio))}")


if __name__ == "__main__":
    main()