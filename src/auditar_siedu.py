#!/usr/bin/env python3
"""
auditar_siedu.py - inspecciona y audita la cobertura de la matriz SIEDU (INE).

Seguridad: openpyxl y pandas solo LEEN celdas. Nunca ejecutan macros (VBA) de un
.xlsm, asi que no hace falta abrir el archivo en Excel.

Flujo (de menos a mas especifico, porque no se conoce de antemano la estructura):

  1) Ver que hojas hay y como se ven sus primeras filas:
       python auditar_siedu.py inspeccionar matriz_siedu_publicacion.xlsm

  2) Ubicar donde aparecen los indicadores que interesan (coordenadas de celda):
       python auditar_siedu.py buscar matriz_siedu_publicacion.xlsm veredas pobreza "fondo comun"

  3) Con la hoja y las columnas ya identificadas, medir cobertura por comuna:
       python auditar_siedu.py cobertura matriz_siedu_publicacion.xlsm \
           --hoja "NOMBRE_HOJA" --fila-encabezado 1 --col-comuna "comuna" \
           --cols veredas pobreza fondo [--col-grupo medicion] [--listar-faltantes]

Dependencias: pandas, openpyxl.
"""
import argparse
import re
import sys
import unicodedata

import pandas as pd
from openpyxl import load_workbook


def norm(texto) -> str:
    """Minusculas, sin tildes y con espacios colapsados. Para comparar nombres."""
    s = unicodedata.normalize("NFKD", str(texto))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


def abrir_solo_lectura(ruta):
    # read_only: no carga toda la hoja en memoria. data_only: valores, no formulas.
    # keep_vba=False (default): ignora el codigo VBA, no se ejecuta nada.
    return load_workbook(ruta, read_only=True, data_only=True, keep_vba=False)


# --------------------------------------------------------------------------- #
# 1) inspeccionar
# --------------------------------------------------------------------------- #
def cmd_inspeccionar(args):
    wb = abrir_solo_lectura(args.ruta)
    for ws in wb.worksheets:
        print(f"\n=== Hoja: {ws.title!r}  (filas~{ws.max_row}, columnas~{ws.max_column})")
        for i, fila in enumerate(ws.iter_rows(values_only=True, max_row=args.filas), start=1):
            celdas = ["" if v is None else str(v)[:22] for v in fila[: args.columnas]]
            print(f"{i:>3} | " + " | ".join(celdas))
    wb.close()


# --------------------------------------------------------------------------- #
# 2) buscar
# --------------------------------------------------------------------------- #
def cmd_buscar(args):
    terminos = [norm(t) for t in args.terminos]
    wb = abrir_solo_lectura(args.ruta)
    for ws in wb.worksheets:
        hallazgos = {t: [] for t in terminos}
        for r, fila in enumerate(ws.iter_rows(values_only=True), start=1):
            for c, v in enumerate(fila, start=1):
                if isinstance(v, str):
                    nv = norm(v)
                    for t in terminos:
                        if t in nv and len(hallazgos[t]) < args.max:
                            hallazgos[t].append((r, c, v[:70]))
        if any(hallazgos.values()):
            print(f"\n=== Hoja: {ws.title!r}")
            for t, lista in hallazgos.items():
                for r, c, v in lista:
                    print(f"  [{t}] fila {r}, col {c}: {v}")
    wb.close()


# --------------------------------------------------------------------------- #
# 3) cobertura
# --------------------------------------------------------------------------- #
def resolver_columnas(df, token):
    """Columnas cuyo nombre normalizado contiene el token normalizado."""
    t = norm(token)
    return [c for c in df.columns if t in norm(c)]


def cmd_cobertura(args):
    df = pd.read_excel(
        args.ruta,
        sheet_name=args.hoja,
        header=args.fila_encabezado - 1,
        engine="openpyxl",
        dtype=object,  # no deja que pandas adivine tipos: asi vemos los textos tipo "s/d"
    )

    cand = resolver_columnas(df, args.col_comuna)
    if len(cand) != 1:
        sys.exit(f"Columna de comuna ambigua o inexistente para {args.col_comuna!r}: {cand}\n"
                 f"Columnas disponibles: {list(df.columns)[:40]}")
    col_comuna = cand[0]
    df = df[df[col_comuna].notna()]
    total_comunas = df[col_comuna].nunique()

    col_grupo = None
    if args.col_grupo:
        cg = resolver_columnas(df, args.col_grupo)
        if len(cg) != 1:
            sys.exit(f"Columna de grupo ambigua o inexistente para {args.col_grupo!r}: {cg}")
        col_grupo = cg[0]

    cols = []
    for token in args.cols:
        encontradas = resolver_columnas(df, token)
        if not encontradas:
            print(f"AVISO: ninguna columna coincide con {token!r}")
        cols += [c for c in encontradas if c not in cols and c not in (col_comuna, col_grupo)]
    if not cols:
        sys.exit("No se encontro ninguna columna de indicador. Revisa --cols.")

    grupos = [("(todo)", df)] if col_grupo is None else list(df.groupby(col_grupo, dropna=False))

    filas, textos = [], {}
    for nombre_g, sub in grupos:
        for col in cols:
            num = pd.to_numeric(sub[col], errors="coerce")
            con_dato = sub.loc[num.notna(), col_comuna].nunique()
            filas.append({
                "grupo": nombre_g,
                "columna": str(col)[:60],
                "comunas_con_dato": con_dato,
                "cobertura_%": round(100 * con_dato / total_comunas, 1),
            })
            # valores no vacios que no son numeros ("s/d", "No aplica", etc.)
            no_num = sub.loc[num.isna() & sub[col].notna(), col].astype(str)
            if len(no_num):
                textos[(nombre_g, str(col)[:60])] = no_num.value_counts().head(5).to_dict()
            if args.listar_faltantes:
                faltan = sorted(set(sub[col_comuna]) - set(sub.loc[num.notna(), col_comuna]))
                if faltan:
                    print(f"\nSin dato [{nombre_g} | {str(col)[:50]}] ({len(faltan)}): "
                          f"{', '.join(map(str, faltan[:40]))}{' ...' if len(faltan) > 40 else ''}")

    print(f"\nComunas distintas en la hoja: {total_comunas}\n")
    print(pd.DataFrame(filas).to_string(index=False))
    if textos:
        print("\nValores NO numericos encontrados (posibles categorias de 'sin dato'):")
        for k, v in textos.items():
            print(f"  {k}: {v}")


# --------------------------------------------------------------------------- #
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)

    a = sp.add_parser("inspeccionar", help="lista hojas y primeras filas")
    a.add_argument("ruta")
    a.add_argument("--filas", type=int, default=6)
    a.add_argument("--columnas", type=int, default=12)
    a.set_defaults(fn=cmd_inspeccionar)

    b = sp.add_parser("buscar", help="ubica celdas de texto que contienen los terminos")
    b.add_argument("ruta")
    b.add_argument("terminos", nargs="+")
    b.add_argument("--max", type=int, default=15, help="max. hallazgos por termino y hoja")
    b.set_defaults(fn=cmd_buscar)

    c = sp.add_parser("cobertura", help="% de comunas con dato por indicador (y por grupo)")
    c.add_argument("ruta")
    c.add_argument("--hoja", required=True)
    c.add_argument("--fila-encabezado", type=int, default=1)
    c.add_argument("--col-comuna", required=True)
    c.add_argument("--col-grupo", help="p.ej. medicion o anio, si la tabla es larga")
    c.add_argument("--cols", nargs="+", required=True, help="fragmentos de nombre de columna")
    c.add_argument("--listar-faltantes", action="store_true")
    c.set_defaults(fn=cmd_cobertura)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
