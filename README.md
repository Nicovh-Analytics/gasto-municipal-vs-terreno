# gasto-municipal-vs-terreno

Contraste entre el gasto municipal declarado y el estado físico de la infraestructura pública, por comuna.

Contrasta, a nivel comuna, lo que los municipios declaran gastar (SINIM / BEP) con el estado
físico observado (SIEDU, encuesta INE 2019 de plazas y fotos de terreno propias).
La "eficiencia" se mide como residuo de una regresión: estado real menos estado esperado dado el
gasto y el contexto. El residuo es una **bandera para revisar**, no un veredicto.

## Estado
Fase 0: datos de gasto cargados (BEP 2025). Pendiente: matriz SIEDU, años 2020-2024, m² de áreas verdes.

## Estructura
- `src/bep_a_tabla.py`: informes BEP (xlsx) → tabla larga (comuna, área, cuenta, monto).
- `src/pruebas_desviacion.py`: pruebas de consistencia sobre esa tabla.
- `src/auditar_siedu.py`: inspección y cobertura de la matriz SIEDU.
- `docs/decisiones.md`: decisiones, alcance y límites conocidos.
- `LICENSE`: MIT (igual que tus otros repos). Los datos de origen mantienen la licencia de cada fuente.
- `data/raw/`: originales descargados de la fuente oficial (no se versionan).
- `data/processed/`: tablas derivadas (no se versionan).

## Uso
```
pip install -r requirements.txt
python src/bep_a_tabla.py data/raw/*GASTOS_MUNICIPALES*.xlsx --salida data/processed/bep_2025.csv.gz
python src/pruebas_desviacion.py data/processed/bep_2025.csv.gz
```

## Fuentes
SINIM/SUBDERE (balance de ejecución presupuestaria), INE-CNDT-MINVU (SIEDU, indicador IS_40),
INE (calidad de plazas y parques 2019). Todo se extrae de la fuente oficial, no de datasets de terceros.
