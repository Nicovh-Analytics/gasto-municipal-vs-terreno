#!/usr/bin/env python3
"""
pruebas_desviacion.py - pruebas de consistencia sobre la tabla larga de bep_a_tabla.py
(gastos municipales, un anio). Imprime banderas para revisar, no veredictos.

Uso: python src/pruebas_desviacion.py data/processed/bep_2025.csv.gz
"""
import sys
import pandas as pd

JARD, ALUM, ASEO, OTROS, SG = ("215.22.08.003.000.000", "215.22.08.004.000.000",
                               "215.22.08.001.000.000", "215.22.08.999.000.000",
                               "215.22.08.000.000.000")
SC = "Servicios Comunitarios"


def main(ruta):
    d = pd.read_csv(ruta)
    d = d[d["sector"] == "MUNICIPAL"]
    ancho = d.pivot_table(index=["comuna", "area_gestion"], columns="cuenta", values="monto", aggfunc="sum")

    # 1) subtotal = suma de hijas directas (nivel .NN.000.000 -> .NN.MMM.000.000)
    padre = SG
    hijas = [c for c in ancho.columns if c.startswith("215.22.08.") and c != padre and c.endswith(".000.000")]
    dif = (ancho[padre].fillna(0) - ancho[hijas].fillna(0).sum(axis=1)).abs()
    print("== 1) 22.08 no cuadra con sus cuentas hijas:")
    print(dif[dif > 1].to_string() or "ninguna")

    sc = ancho.xs(SC, level="area_gestion")
    # 2) peso de 'Otros' dentro de servicios generales
    r = (sc[OTROS] / sc[SG]).dropna()
    print(f"\n== 2) 'Otros'/servicios generales: mediana {r.median():.1%}; > 50%: {(r > .5).sum()} de {len(r)}")
    print(r[r > .5].sort_values(ascending=False).head(15).round(2).to_string())

    # 3) sin gasto declarado en aseo, jardines y alumbrado
    cero = sc[(sc[[ASEO, JARD, ALUM]].fillna(0) == 0).all(axis=1)].index.tolist()
    print(f"\n== 3) sin aseo+jardines+alumbrado ({len(cero)}): {', '.join(cero[:40])}")

    # 4) jardines imputados fuera de Servicios Comunitarios
    fuera = ancho.reset_index().query("area_gestion != @SC and `215.22.08.003.000.000` > 0")
    print(f"\n== 4) jardines fuera de {SC}: {len(fuera)} filas")
    print(fuera.groupby("area_gestion")["comuna"].apply(lambda s: ", ".join(s.head(8))).to_string())

    # 5) extremos del peso de jardines en el subtitulo 22 de Servicios Comunitarios
    j = (sc[JARD] / sc["215.22.00.000.000.000"]).replace([float("inf")], pd.NA).dropna()
    print(f"\n== 5) jardines/subt.22 (SC): mediana {j.median():.1%}, p90 {j.quantile(.9):.1%}")
    print(j.sort_values(ascending=False).head(10).round(3).to_string())


if __name__ == "__main__":
    main(sys.argv[1])
