#!/usr/bin/env python3
"""
bep_a_tabla.py - convierte los informes BEP de SINIM (xlsx) a una tabla larga.

Entrada: xlsx con la estructura observada en los informes 2025:
  fila 3: "AÑO 2025"; una fila de codigos de cuenta (215.22.08.003...) justo sobre
  la fila de etiquetas, que parte con "Codigo | Comuna | Sector | Area de Gestion |
  Trimestre | <glosas>". Las filas "Region de ..." no tienen comuna y se descartan.
Salida (csv.gz): anio, archivo, codigo_comuna, comuna, sector, area_gestion,
  trimestre, cuenta, glosa, monto.  La columna sin codigo (ultima) queda como TOTAL.
Solo lee celdas (openpyxl read-only); no ejecuta nada del archivo.

Uso:
  python src/bep_a_tabla.py data/raw/*.xlsx --salida data/processed/bep_2025.csv.gz
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd


def leer_informe(ruta: Path) -> pd.DataFrame:
    raw = pd.read_excel(ruta, header=None, engine="openpyxl", dtype=object)

    # fila de etiquetas = la que tiene "Codigo" y "Comuna"
    fila_et = next((i for i in range(min(15, len(raw)))
                    if {"Código", "Comuna"} <= {str(v).strip() for v in raw.iloc[i]}), None)
    if fila_et is None:
        sys.exit(f"{ruta.name}: no encontre la fila de etiquetas (Código/Comuna)")
    fila_cod = fila_et - 1

    anio = next((int(m.group()) for v in raw.iloc[:fila_et, :3].to_numpy().ravel()
                 if (m := re.search(r"\d{4}", str(v)))), None)

    etiquetas = [str(v).strip() for v in raw.iloc[fila_et]]
    codigos = [str(v).strip() for v in raw.iloc[fila_cod]]
    ident = {n: etiquetas.index(n) for n in ("Código", "Comuna", "Sector", "Área de Gestión", "Trimestre")}
    cuentas = [(j, codigos[j] if codigos[j] not in ("nan", "") else "TOTAL", etiquetas[j])
               for j in range(max(ident.values()) + 1, raw.shape[1])
               if etiquetas[j] not in ("nan", "")]

    datos = raw.iloc[fila_et + 1:].reset_index(drop=True)
    datos = datos[datos.iloc[:, ident["Comuna"]].notna()]

    cols_idx = [j for j, _, _ in cuentas]
    montos = datos.iloc[:, cols_idx].apply(pd.to_numeric, errors="coerce")
    montos.columns = [c for _, c, _ in cuentas]
    base = pd.DataFrame({
        "codigo_comuna": datos.iloc[:, ident["Código"]].to_numpy(),
        "comuna": datos.iloc[:, ident["Comuna"]].astype(str).str.strip().to_numpy(),
        "sector": datos.iloc[:, ident["Sector"]].astype(str).str.strip().to_numpy(),
        "area_gestion": datos.iloc[:, ident["Área de Gestión"]].astype(str).str.strip().to_numpy(),
        "trimestre": datos.iloc[:, ident["Trimestre"]].to_numpy(),
    })
    base = pd.concat([base, montos.reset_index(drop=True)], axis=1)

    largo = base.melt(id_vars=list(base.columns[:5]), var_name="cuenta", value_name="monto")
    largo = largo[largo["monto"].notna()]            # se descartan vacios; los ceros se conservan
    glosa = {c: g for _, c, g in cuentas}
    largo["glosa"] = largo["cuenta"].map(glosa)
    largo.insert(0, "archivo", ruta.name.split("-", 1)[-1])
    largo.insert(0, "anio", anio)
    return largo


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("rutas", nargs="+", type=Path)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    out = pd.concat([leer_informe(r) for r in a.rutas], ignore_index=True)
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(a.salida, index=False, compression="infer")
    print(f"{len(out):,} filas | {out['comuna'].nunique()} comunas | archivos: {out['archivo'].nunique()} -> {a.salida}")


if __name__ == "__main__":
    main()
