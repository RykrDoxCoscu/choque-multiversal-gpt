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
- Implementado y probado con recursos sintéticos: decodificación PCX indexado
  SFF v1 (incluida paleta compartida y enlaces), PNG SFF v2 (10/11/12),
  atlas WebP HD/móvil, recorte transparente preservando ancla, deduplicación,
  volteos H/V y metadatos intermedios de animaciones. 14 pruebas adicionales.
- Pendiente: otros códecs SFF v2 y mezcla/transformaciones AIR extendidas,
  adaptación real de colisiones y tiempos al motor, registro de personajes con
  material propio, estados de transformación, pruebas de combate y online.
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

## Conversión gráfica de recursos propios/autorizados

El conversor offline requiere Pillow 10+ con WebP (probado con 13.0.0). No
añade dependencias al juego web ni altera su código. Primero auditar el
material y después elegir explícitamente las acciones originales que se desean
convertir. El mapa se crea como JSON, por ejemplo para un SFF/AIR sintético:

```json
{"idle":0,"walk_fwd":20,"punch_light":200}
```

Los números son ejemplos de identificación, no un mapeo universal. La escala
también requiere la revisión del tamaño real de los sprites. Ejecutar:

```sh
python3 importaciones/convertir_atlas.py --sff original.sff --air original.air \
  --mapa mapa.json --escala 1.0 --salida resultado_original --recursos-propios
python3 -m unittest discover -s importaciones -p 'test_*.py' -v
```

La carpeta nueva incluye `atlas/poses_NNN.webp`, `atlas_h/poses_NNN.webp`,
`tabla.json` con el formato de filas que lee HDSPEC, `animaciones.json` con
duraciones originales (incluidos 0 y -1), bucles y cajas AIR, y `resumen.json`.
Los rectángulos del atlas son pares para que el escalado HQ=.5 del motor
tenga coordenadas enteras. Se recorta solo transparencia; no se reescala
la imagen HD ni se añaden poses. Los efectos se pueden mapear por separado
si los recursos originales están separados. La versión móvil reduce a la
mitad mediante filtro BOX; queda pendiente validar su aspecto en el juego.

Limitaciones explícitas: el conversor acepta archivos SFF/AIR locales separados,
no descodifica todos los códecs SFF, no interpreta CNS/CMD ni genera lógica
de combate. En SFF v1 admite PCX indexado de 8 bits; en SFF v2 PNG indexado
o verdadero color con los códigos 10/11/12. La paleta SFF se interpreta con
índice cero transparente, los demás índices conservan alfa declarado en v2;
no cubre variantes de paleta externas ACT. El valor de ancla resultante
supone desplazamiento AIR después del volteo. La presencia de mezcla o
transformaciones extendidas en las acciones seleccionadas detiene la
conversión: no se afirma equivalencia visual en esos casos. Los datos
de colisión y tiempo del archivo intermedio no se aplican automáticamente
a HATK, VAR214 ni al motor. No se generan retratos ni se modifica el roster.
Las pruebas se realizaron exclusivamente con figuras geométricas sintéticas;
no se convirtieron los paquetes de terceros auditados anteriormente.

## Integración aislada con el motor 2D

El adaptador de pruebas genera una copia HTML nueva junto al `index.html`:
no escribe en el HTML principal, no cambia el roster original ni modifica
la versión de producción. Añade un perfil de ensayo original de estadísticas
provisionales, no un luchador terminado. La demo tiene distinta versión de
protocolo de red para no mezclarla con la versión normal.

La carpeta de entrada debe estar bajo la raíz del juego, contener los atlas
HD/móviles y los JSON del conversor, y mapear explícitamente `idle`,
`punch_light`, `special_236` y `special_214`. Los tres ataques deben tener
arranque, fase de impacto con cajas y recuperación con tiempos finitos.
Se validan límites de páginas y rectángulos, correspondencia HD/móvil,
cajas y metadatos antes de generar la demo. Ante cambios en las firmas
del motor, se detiene en lugar de aplicar sustituciones ambiguas.

```sh
python3 importaciones/integrar_atlas.py --index index.html --atlas resultado_original \
  --salida demo_atlas.html --id sonda --recursos-propios
python3 -m http.server 8000
# Abrir demo_atlas.html en el servidor local, no index.html.
```

El perfil de ensayo usa los tiempos del motor y pondera la selección de cuadros
según las duraciones AIR dentro de cada fase; no es una traducción exacta de
todas las temporizaciones del juego fuente. El mismo selector alimenta el
render y las cajas cuerpo a cuerpo: se prueban rectángulos múltiples reales
sin rellenar el espacio entre ellos, con orientación según el lado y escala
lógica del render del motor (0.5 × escala gráfica). Los cuadros vacíos de
hurtbox usan la caja estándar en vez de otorgar invulnerabilidad implícita.
La visualización de depuración usa las cajas importadas cuando están presentes.
Acciones no suministradas conservan el respaldo procedural. Los efectos
del luchador de prueba son propios/genéricos y sus parámetros no están balanceados.

**Comprobación reproducible (17-12-2026):**

```sh
python3 -m unittest discover -s importaciones -p 'test_*.py' -v
python3 importaciones/prueba_motor_atlas.py --index index.html
```

- 39 pruebas Python superadas (18 del auditor, 14 del conversor, 7 de integración).
- 32 pruebas del JavaScript real del motor en Node VM usando DOM, Canvas e Image
  simulados. Se genera únicamente una fixture geométrica sintética.
- Seis especiales 236/214 L/M/H de la sonda: entrada por comandos, selección
  de cuadro, daño y retorno a reposo. Se probaron cajas separadas, hueco sin
  impacto, alcance y orientación izquierda.
- Regresión de los 18 comandos 214 L/M/H de los seis originales: hash lógico
  idéntico a la revisión base d6362e4 en cada secuencia controlada, con respaldo
  procedural por ausencia de atlas originales en la fixture. No es una
  validación visual ni de balance de esos 18 movimientos.
- Igual hash local en simulaciones HD/móvil con entradas idénticas, y
  comprobación de ejecución en entrenamiento y CPU. No es una prueba WebRTC.
- No se pudo iniciar Chromium real en el entorno de prueba (faltaba el binario).
  El aspecto real, los controles táctiles, el audio, la carga de arte original
  y las partidas online siguen pendientes de comprobar.
- Colisiones importadas: solo cuerpo a cuerpo del perfil de ensayo; no se han
  adaptado proyectiles, asistencias, súper especiales, transformaciones ni
  estados CNS. No se han integrado sprites de terceros ni nuevos luchadores
  en el juego principal.
