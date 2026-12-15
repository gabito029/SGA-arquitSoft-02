# Quickstart: validar el detector de pedidos inusuales (007)

Todo en **local**. 007 no se despliega sin la confirmación de la autora.

## 1. Levantar y entrenar

```
cd tecnologia
docker compose up -d --build --scale api=2
docker compose logs api | grep -i "modelo"        # el entrypoint entrenó (--si-no-existe)
```

Se espera la línea `Modelo … entrenado con ~450 líneas`, o `ya existe` en la segunda réplica.

## 2. Pedido inusual (US1)

1. Inicia sesión como `oficial.bim11` y registra y envía una solicitud de **400** raciones
   (INT-001). Lo habitual para la BIM-11 son unas 40.
2. Abre el detalle como `oficial.bim11`: **no** hay aviso (aclaración Q2).
3. Abre el detalle como `cmdte.bim11`: hay un aviso general y, en la ración, el motivo "Pide 10
   veces más que el promedio de su unidad…".
4. Firma como `cmdte.bim11`: se acepta igual que sin aviso (FR-005).

## 3. Pedido habitual

Registra y envía 40 raciones y 20 frazadas. Ningún rol ve aviso.

## 4. Sin modelo y con falla (US2)

```
docker compose exec api rm /datos/modelos/detector.joblib
```

Envía una solicitud inusual: se envía bien y no tiene aviso. En el log aparece una advertencia
`detector sin modelo`. Vuelve a entrenar con el comando de [comandos-ia.md](contracts/comandos-ia.md).

## 5. Reentrenar y persistencia (US3)

```
docker compose exec api python -m app.modules.rules.entrenar
docker compose up -d --force-recreate api
```

El modelo sigue ahí después de recrear los contenedores: un pedido inusual nuevo tiene aviso.

## 6. Métrica

```
cd tecnologia/backend
python -m app.modules.rules.evaluar --salida ../../evidencias/IA
```

Se espera una precisión ≥ 0,80, con el informe en `evidencias/IA/informe.md`.

## 7. Pruebas

```
pytest tests -k "inusual or detector or historial_pedido"      # unidad + integración
pytest tests/integracion/test_eq01_control_acceso.py           # EQ-01 con el aviso
cd ../frontend && npx jest AvisoInusual DetalleSolicitud
```
