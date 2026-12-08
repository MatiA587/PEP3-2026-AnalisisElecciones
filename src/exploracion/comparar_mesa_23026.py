
import pandas as pd

RUTA_EXCEL = "data/raw/actas_eg_2019.xlsx"

df = pd.read_excel(RUTA_EXCEL, sheet_name="Data")

# Identificación exacta de la mesa
CODIGO_MESA = 100320227740000103

mesa = df[df["Código Mesa"] == CODIGO_MESA].copy()

# Valores corregidos según nuestra revisión documental
acta_corregida = {
    "Presidente y Vicepresidente": {
        "CC": 3,
        "FPV": 1,
        "MTS": 11,
        "UCS": 1,
        "MAS - IPSP": 155,
        "21F": 4,
        "PDC": 7,
        "MNR": 1,
        "PAN-BOL": 1,
        "Votos Válidos": 184,
        "Blancos": 11,
        "Nulos": 6,
    },

    "Diputados Uninominales": {
        "CC": 2,
        "FPV": 5,
        "MTS": 19,
        "UCS": 0,
        "MAS - IPSP": 58,
        "21F": 1,
        "PDC": 0,
        "MNR": 0,
        "PAN-BOL": 0,
        "Votos Válidos": 85,
        "Blancos": 110,
        "Nulos": 6,
    }
}

print("\n==========================================")
print("COMPARACIÓN: EXCEL VS ACTA CORREGIDA")
print("MESA 23026 - CAYIMBAYA")
print("==========================================")

for eleccion, valores_acta in acta_corregida.items():

    registro = mesa[mesa["Elección"] == eleccion]

    if registro.empty:
        print(f"\nNo se encontró: {eleccion}")
        continue

    registro = registro.iloc[0]

    print(f"\n--- {eleccion} ---")

    for columna, valor_acta in valores_acta.items():

        valor_excel = registro[columna]
        diferencia = valor_excel - valor_acta

        estado = "COINCIDE" if diferencia == 0 else "DIFERENCIA"

        print(
            f"{columna:18} | "
            f"Excel: {valor_excel:4} | "
            f"Acta: {valor_acta:4} | "
            f"Diferencia: {diferencia:4} | "
            f"{estado}"
        )

print("\n==========================================")
print("FIN DE LA COMPARACIÓN")
print("==========================================")
