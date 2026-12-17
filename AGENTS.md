# Guía para asistentes de IA (ChatGPT, Codex u otros)

Este repositorio es una **copia de trabajo** de *Choque Multiverso*, un juego de peleas por equipos
para el navegador, hecho en HTML + JavaScript puro, sin compilador ni dependencias de npm.
Lee esta guía completa antes de cambiar nada. El dueño del proyecto escribe en **español**:
responde y escribe comentarios, textos del juego y mensajes de commit en español.

## Visión y alcance

Choque Multiverso es un juego de lucha crossover por equipos cuya referencia principal de jugabilidad es Dragon Ball FighterZ. Busca combate rápido, técnico y cinematográfico, con personajes de diferentes universos y personajes originales, mediante implementaciones propias.

**Etapa 1 (activa): versión definitiva 2D.** Priorizar exclusivamente `index.html`, sprites y escenarios 2D. No desarrollar ni modificar las pruebas 2.5D salvo autorización expresa. Mantener la lógica de combate separable de la representación gráfica sin emprender reestructuraciones masivas innecesarias.

**Etapa 2 (futura): 2.5D.** Comenzar únicamente después de validar la versión 2D y recibir aprobación del propietario. Reutilizar el motor de combate y conservar los experimentos existentes.

## Reglas del proyecto

1. **Libertad creativa multiverso.** Se permiten personajes originales y de franquicias existentes, con sus habilidades y diseños de referencia. Identifica los recursos de terceros y verifica las licencias y permisos antes de distribuir públicamente o comercializar contenido protegido. Conserva una identidad propia para el juego.
2. **El arte de los personajes es del dueño.** Los sprites de `sprites/` vienen de ilustraciones
   suyas. No los reemplaces por arte generado sin que él lo pida; si falta una animación, el juego
   usa un dibujo procedural de respaldo.
3. **Todo debe seguir funcionando en PC y en celular** (controles táctiles, memoria baja).
4. **No rompas el modo en línea.** Usa *lockstep* determinista: la simulación debe dar el mismo
   resultado en las dos máquinas. No uses `Math.random()` ni tiempo real dentro de la lógica de
   la partida en línea sin revisar cómo lo maneja el código existente (`hashG`, `NET`).
5. **Sin pasos de compilación.** El juego se abre tal cual con GitHub Pages o un servidor estático
   (`python3 -m http.server`). No introduzcas bundlers, frameworks ni npm.
6. Haz cambios pequeños y probados; explica qué cambiaste y cómo probarlo.

## Objetivos funcionales de la etapa 1

- Combate 3 contra 3, asistencias A/B, cambio de luchador y recargas independientes.
- Combos automáticos y manuales, terrestres y aéreos; rebotes, agarres, bloqueos y contragolpes.
- Evaluar e implementar equivalentes propios de Super Dash, Vanish, Reflect, Dragon Rush y encadenamiento de súper ataques (DHC), respetando el balance y el modo online.
- Medidor de energía, súper nivel 1 y 3, Furia, transformaciones cuando correspondan y finales cinematográficos 2D.
- Hitboxes y hurtboxes coherentes con los sprites; arranque, impacto y recuperación verificables; balance por arquetipos, no por poder canónico.
- IA con dificultades, entrenamiento, multijugador local y online, teclado, controles táctiles y mandos.
- Escenarios, HUD, menús, sonido y efectos 2D optimizados para PC y celular.

Estos objetivos no certifican que las funciones estén implementadas. Auditar el código antes de asignar estados o introducir cambios. No sustituir mecánicas existentes sin evaluar su funcionamiento.

## Flujo de trabajo y eficiencia

- Leer esta guía y revisar únicamente los archivos relevantes antes de editar. Reutilizar código y recursos válidos; evitar regeneraciones y duplicaciones.
- Agrupar cambios relacionados en tareas completas, con modificaciones pequeñas y comprobables. No introducir dependencias ni desarrollar 2.5D en paralelo.
- Mantener un registro breve de avances, pruebas, errores y pendientes; distinguir implementado, probado y pendiente. No afirmar que una prueba se ejecutó si no se ejecutó.
- Para personajes, conservar diseños aprobados y entregar recursos completos y verificados en un ZIP por personaje cuando se solicite un paquete. Usar cuadros fuente de 512 × 512 px transparentes, orientación a la derecha y escala/ancla coherentes; adaptar a los atlas WebP existentes sin perder calidad ni recortar efectos. Mantener atlas móviles y retratos coherentes.
- No generar arte nuevo sin solicitud del propietario. No agregar movimientos innecesarios ni sustituir diseños aprobados.

## Criterios de aceptación de la versión 2D

Verificar con evidencia antes de declarar terminada la etapa:

- [ ] Motor estable y fluido.
- [ ] Mecánicas principales inspiradas en FighterZ.
- [ ] Combate 3 vs. 3.
- [ ] Asistencias y cambios funcionales.
- [ ] Animaciones completas de los luchadores incluidos.
- [ ] Especiales y súper ataques funcionales.
- [ ] Hitboxes y daño sincronizados.
- [ ] Balance competitivo.
- [ ] IA funcional.
- [ ] Multijugador online estable y determinista.
- [ ] Compatibilidad PC y celulares.
- [ ] Compatibilidad con mandos.
- [ ] Interfaz y escenarios definitivos.
- [ ] Pruebas integrales y corrección de errores.

Probar regresiones en los cuatro modos existentes, incluyendo sincronización de `hashG` en partidas online cuando el entorno lo permita. Registrar limitaciones de prueba. La aprobación final corresponde al propietario.

## Archivos

| Archivo | Qué es |
|---|---|
| `index.html` | **El juego completo** (~210 KB): HTML, CSS y todo el JS en un solo archivo. |
| `prueba-25d-completa.html` | Copia de `index.html` con escenario 3D (modo 2.5D) usando `d25.js`. Experimental. |
| `prueba-25d.html` | Primera prueba 2.5D, más simple. Experimental. |
| `d25.js` | Módulo ES que dibuja el escenario 3D con Three.js y pone la pelea 2D sobre un plano. |
| `three.module.min.js` | Three.js (licencia MIT, `THREE-LICENSE.txt`). |
| `peerjs.min.js` | PeerJS para el modo en línea (licencia MIT, `PEERJS-LICENSE.txt`). |
| `sprites/<id>/` | Arte de cada personaje: `atlas/` (alta calidad), `atlas_h/` (mitad de resolución para celulares), `select.webp` (retrato de selección), `portrait.png` en algunos. |

## Estructura de `index.html`

El JS está dentro de un único bloque `<script>{ ... }</script>`. Secciones (busca los comentarios
`/* ---------- ... ---------- */`):

- **Constantes y roster** (al principio): `W=960,H=540` (resolución lógica), `STW=1440` (ancho del
  escenario), `GY=452` (altura del suelo). El juego se pinta en pixel art a 480×270 y se escala.
  - `R` = lista de personajes. Cada uno: `id`, `n` (nombre), `sn` (nombre corto), `g` (grupo),
    `ds` (descripción), `hp`, `spd`, `pow`, `jmp`, `s` (escala), `sp`/`spn` (especial), `tc`
    (combo de botón), `asA`/`asB` (asistencias), `mv` (especiales `S`, `6S`, `2S`), `su`/`sun`
    (súper nivel 1), `sun3` (súper nivel 3), colores `spc`/`suc`, y `pal`/`look`/`leg`/`head`/`ex`
    para el dibujo procedural de respaldo.
  - `SPEC` = proyectiles (velocidad, radio, daño, aturdimiento).
  - `GCOL` = colores por grupo (`Héroes`, `Guerreros`, `Ring`).
  - `S` = estado global de menús y opciones (`mode`: `1p`, `2p`, `online`, `train`).
- **sonido**, **pixel art: rasterizador de sprites**, **escenario en pixel art**.
- **golpes**, **partida** (crear equipos, rondas, cambio de personaje).
- **entradas**: `KM` define el teclado; `ai()` es la IA de la CPU; también controles táctiles.
- **física y golpes**: movimiento, colisiones, bloqueo, combos, medidor, súper.
- **render en pixel art**.
- **sprites dibujados (arte del jugador)**: tablas `KAEN_TABLE`, `ECL_TABLE`, `COR_TABLE`,
  `CRYON_TABLE`, `HUASO_TABLE`, `JEFF_TABLE`. Cada animación es
  `{"s": escala, "f": [[archivo, x, y, anclaX, anclaY, ancho, alto, multiplicadorEscala?], ...]}`;
  el ancla es el punto entre los pies. `HDSPEC` asocia cada personaje con su tabla, su carpeta y
  sus golpes (`atk`). `HATK` dice qué cuadros son arranque, impacto y recuperación de cada golpe.
  Animaciones habituales: `idle, walk_fwd, walk_back, jump, crouch, dash, block_high, block_low,
  punch_light, punch_heavy, kick_light, kick_heavy, combo_basic, combo_air, grab, hit_light,
  hit_heavy, knockdown, getup, stun, intro, taunt, victory, defeat, assist_call` y las de sus
  especiales (`fireball_char`, `tackle`, `pillar`, `whip`, etc.) con sus efectos `*_fx`.
- **bucle**, **menús** (`PORTIMG` = retratos de selección).
- **en línea**: salas con código de 4 letras sobre PeerJS, lockstep con retraso.

Al final se exponen `window.__G25` y `window.__cm` (estado, `start`, `hashG`…) para depurar y
para el modo 2.5D.

## Controles (teclado)

| Acción | Jugador 1 | Jugador 2 |
|---|---|---|
| Moverse / saltar / agacharse | A D W S | Flechas |
| Golpe ligero (L) | F | J |
| Golpe fuerte (H) | G | K |
| Especial (S) | H | L |
| Súper | T | I |
| Asistencia 1 / 2 | R / Y | U / O |
| Dash | V | M |
| Burla (entrada `ta`) | E | N |

Mecánicas clave: combos ligero-ligero-fuerte, lanzamiento y combo aéreo, rebote en el muro,
asistencias con recarga propia, medidor de súper (nivel 1 y nivel 3), *Furia* (dura más cuantos
menos compañeros te queden, recupera vida roja) y *golpe de contra*. La ayuda dentro del juego
(lista `<li>` en `index.html`) las explica.

Notación de movimientos al estilo de juegos de pelea: `6` = adelante, `4` = atrás, `2` = abajo
(por ejemplo `6S` = adelante + especial, `2H` = abajo + fuerte, `jL` = ligero en el aire).

## Roster documentado en la copia de referencia

Verificar el roster real en `R` antes de modificarlo. La Tóxica Invaluable y Rocco Valiente son personajes trabajados posteriormente cuya integración no está confirmada en esta copia.

| id | Nombre | Grupo | Idea |
|---|---|---|---|
| `eclipse` | Doctor Eclipse | Héroes | Hechicero de las sombras: portales y esferas de eclipse. |
| `coraza` | Coraza Escarlata | Héroes | Valeria Montes, ingeniera en armadura: láser, misiles, flota. |
| `kaen` | Kaen | Guerreros | El Puño Ígneo: ninja de fuego rápido, bola de fuego y corte antiaéreo. |
| `jeff` | Jeff | Guerreros | El Vaquero de Llamas: cadena ardiente de largo alcance. |
| `huaso` | Huaso | Guerreros | Jinete del campo chileno: lazo, pasos de cueca y carga a caballo. |
| `cryon` | Cryon | Guerreros | Guardián del glaciar: dardos, escudos y lanzas de hielo. |

## Cómo añadir un personaje nuevo

1. Añade su entrada a `R` (copia una existente como plantilla y cambia todo: nombre, stats,
   especiales, colores, dibujo de respaldo).
2. Pon su arte en `sprites/<id>/atlas/` (WebP, cuadros en fila) y una copia a mitad de tamaño en
   `sprites/<id>/atlas_h/` con los mismos nombres. Añade `select.webp` y regístralo en `PORTIMG`.
3. Crea su tabla de animaciones `<ID>_TABLE` y añádela a `HDSPEC` con su `base`, `t` y `atk`.
4. Si usa un proyectil nuevo, defínelo en `SPEC`.
5. Prueba en 1 jugador, 2 jugadores, entrenamiento y, si puedes, en línea.

## Probar

```
python3 -m http.server 8000
# abre http://localhost:8000/ (versión 2D prioritaria)
```

Para publicar: Settings → Pages → *Deploy from a branch* → `main` / `(root)`.

## Origen de esta copia

Copiado del repositorio `RykrDoxCoscu/Choque-Multiverso` (rama `main`, commit `f4adfe5`,
15 de diciembre de 2026) sin historial. El repositorio original sigue su propio desarrollo por
separado; los cambios de aquí no se envían allí automáticamente.
