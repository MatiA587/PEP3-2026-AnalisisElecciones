#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
crear_datos_demo.py
===================

Genera DOS fuentes de prueba a partir del Excel original del proyecto
(actas_eg_2019.xlsx) para poder probar `comparador_fuentes.py`.

  demo/fuente_A.xlsx : subconjunto real (Bolivia, una elección).
  demo/fuente_B.csv  : copia SIMULADA de A con cambios artificiales:
                       - ~3 % de actas con ruido pequeño (±1 a ±3 votos),
                       - ~0,3 % de actas con un cambio grande en un partido,
                       - algunas actas eliminadas y otras agregadas,
                       - separador ';' y columna renombrada ('MAS-IPSP').

⚠ La fuente B es 100 % SINTÉTICA: no representa al TREP ni a ningún cómputo real.
   Sirve solo para ver el programa funcionando.

Uso:
    python crear_datos_demo.py ruta/a/actas_eg_2019.xlsx
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("excel", help="Ruta a actas_eg_2019.xlsx")
    ap.add_argument("--hoja", default="Data")
    ap.add_argument("--pais", default="Bolivia")
    ap.add_argument("--eleccion", default="Presidente y Vicepresidente")
    ap.add_argument("--salida", default="demo")
    ap.add_argument("--semilla", type=int, default=42)
    args = ap.parse_args()

    rng = np.random.default_rng(args.semilla)
    df = pd.read_excel(args.excel, sheet_name=args.hoja)
    df = df[(df["País"] == args.pais) & (df["Elección"] == args.eleccion)].reset_index(drop=True)
    print(f"Registros base: {len(df)}")

    cols_votos = ["CC", "FPV", "MTS", "UCS", "MAS - IPSP", "21F", "PDC", "MNR", "PAN-BOL", "Blancos", "Nulos"]
    b = df.copy()
    n = len(b)

    # ruido pequeño
    idx = rng.choice(n, size=int(n * 0.03), replace=False)
    for i in idx:
        for c in rng.choice(cols_votos, size=rng.integers(1, 3), replace=False):
            b.loc[i, c] = max(0, int(b.loc[i, c]) + int(rng.integers(-3, 4)))

    # cambios grandes (traspaso de votos de MAS a CC)
    idx_g = rng.choice(n, size=max(1, int(n * 0.003)), replace=False)
    for i in idx_g:
        mov = int(b.loc[i, "MAS - IPSP"] * rng.uniform(0.2, 0.6))
        b.loc[i, "MAS - IPSP"] -= mov
        b.loc[i, "CC"] += mov // 2

    # actas faltantes en B y actas nuevas en B
    b = b.drop(index=rng.choice(n, size=40, replace=False))
    nuevas = df.sample(15, random_state=args.semilla).copy()
    nuevas["Código Mesa"] = nuevas["Código Mesa"] + 7
    nuevas = nuevas[~nuevas["Código Mesa"].isin(df["Código Mesa"])]
    b = pd.concat([b, nuevas]).sample(frac=1, random_state=args.semilla)

    b = b.rename(columns={"MAS - IPSP": "MAS-IPSP"})
    out = Path(args.salida)
    out.mkdir(exist_ok=True)
    # Excel solo guarda ~15 dígitos exactos en una celda numérica; el código de mesa
    # tiene 18, así que se guarda como TEXTO para no perder precisión.
    df_a = df.copy()
    df_a["Código Mesa"] = df_a["Código Mesa"].astype(str)
    df_a.to_excel(out / "fuente_A.xlsx", sheet_name="Data", index=False)
    b.to_csv(out / "fuente_B.csv", sep=";", index=False, encoding="utf-8")
    print(f"Listo: {out/'fuente_A.xlsx'} y {out/'fuente_B.csv'}")
    print("Pruebe con:\n  python comparador_fuentes.py demo/fuente_A.xlsx demo/fuente_B.csv --nombre-a TREP --nombre-b Computo")


if __name__ == "__main__":
    main()