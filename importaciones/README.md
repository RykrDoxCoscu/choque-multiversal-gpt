# Importación y validación 2D

## Estado comprobado — 17 de diciembre de 2026

- Implementado: auditor estático de ZIP, DEF, SFF v1/v2 y AIR, sin dependencias
  externas (Python 3.10+). No ejecuta archivos CNS/CMD ni extrae imágenes.
- Probado: 18 pruebas sintéticas de cabeceras, enlaces, cajas, duración, bucles,
  referencias, límites de datos, rutas y CLI.
- Evaluado: 2 ZIP, 30 personajes, 31.130 registros SFF, 5.373 acciones AIR con
  cuadros y 38.158 cuadros en las primeras definiciones de acción. En ambos ZIP
  se comprobó CRC. El filtro conservador registró 302 identificadores de sprites
  no localizados, 138 registros duplicados y 37 incidencias de sintaxis/estructura
  AIR (acciones/bucles repetidos o identificadores negativos no admitidos).
  Estas cifras no son una certificación de fallos en combate: pueden incluir
  recursos compartidos, convenciones específicas del origen o duplicidades.
- Pendiente: decodificador de imágenes v1/v2, generación de atlas WebP HD/móvil,
  adaptación visual y de colisiones al motor, mapeo semántico de acciones propias,
  estados de transformación, pruebas de juego y de determinismo en línea.
- No se han incorporado personajes, sprites, sonidos ni movimientos al motor.
  No se modifica index.html, la versión 2.5D ni main. Los paquetes externos sin
  licencias verificadas permanecen fuera del repositorio.
- El prototipo anterior demo_invitados.py no se reemplaza ni se ejecuta.

## Flujo de bajo consumo

Ejecutar el auditor solamente sobre paquetes nuevos o actualizados. El resumen
en consola sirve para decidir si hay que revisar el informe completo; no cargar
los ZIP, el código entero del juego ni todos los cuadros en la conversación.
No regenerar nada que ya haya superado las pruebas. Los comandos se ejecutan
desde la raíz del repositorio.

```sh
python3 -m unittest discover -s importaciones -p 'test_validar_mugen.py' -v
python3 importaciones/validar_mugen.py "paquete_original.zip" --crc --json auditoria.json
```

El JSON contiene recuentos y avisos por DEF. No se sobrescribe un informe ya
existente. Usar `--estricto` para rechazar avisos además de errores; un código
de salida 1 significa incidencias según las reglas del auditor, no que el ZIP
sea necesariamente ilegible. El código 2 señala un error de archivo/herramienta.
Sin `--crc` se verifican los recursos efectivamente leídos, no el ZIP completo.

Para un material **propio o autorizado**, se puede añadir
`--manifiesto-propio` para incluir anclas declaradas, tamaños, tiempos,
orientación, mezcla, cajas de colisión y bucles; no se genera el manifiesto si
hay errores, IDs duplicados o referencias gráficas que no se resuelven.
Es un formato intermedio, no una tabla HDSPEC/HATK lista para el juego.
Los atributos AIR desconocidos se conservan o se señalan, no se simulan. El
lector v1 solo obtiene dimensiones de la cabecera PCX cuando está disponible;
el lector v2 valida la ubicación de datos, no el contenido gráfico comprimido.
Los efectos y las mecánicas requieren una implementación propia.

No publicar ni bitacorar recursos de terceros sin permisos. Los archivos de
prueba del código son sintéticos y se generan temporalmente. El auditor no
es un antivirus ni un intérprete del juego fuente.
