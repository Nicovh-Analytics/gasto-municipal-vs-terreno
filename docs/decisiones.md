# Decisiones y límites

## Decisiones
- Variable Y del modelo: SIEDU IS_40 (% de manzanas con veredas en buen estado), ~117 comunas.
- Fotos propias: solo para validar casos atípicos (terreno limitado a Santiago).
- Datos extraídos por mí desde fuentes oficiales; repo separado del dashboard DIPRES.
- Calzadas fuera del modelo: no hay referencia oficial comparable.
- Visión computacional (ResNet/YOLO con transfer learning): fase 2.

## Qué cubre el gasto (BEP 2025, 345 comunas)
Aseo, mantención de jardines, alumbrado, semáforos y señalización (22.08.xxx), obras civiles (31.02.004),
pavimentos participativos y rehabilitación de espacios públicos (33.03.001.xxx).
**No existe** cuenta específica de veredas ni de calzadas.

## Límites conocidos
- Un solo año (2025, trimestre 4). El modelo necesita ventana de 3-5 años: bajar 2020-2024.
- Concepto del monto sin confirmar (etiqueta "CXP"; devengado/pagado/por pagar). Montos parecen miles de pesos.
- Personal propio (cuadrillas) no se ve en las cuentas de bienes y servicios.
- "TOTAL" de Gestión Interna incluye aportes al Fondo Común Municipal (y quizá saldo de caja): no usar como gasto.
- Autodeclarado: las banderas piden verificación en contratos, no son conclusiones.

## Pendiente
1. Confirmar concepto y unidad en la metadata de SINIM.
2. Descargar BEP 2020-2024 y m² de áreas verdes con mantención.
3. Descargar y auditar la matriz SIEDU (`auditar_siedu.py`).
4. Verificar si la capa y el formulario INE 2019 son descargables.
5. Protocolo de terreno (Kobo) y muestreo de contratos.
