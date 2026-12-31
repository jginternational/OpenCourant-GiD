# Guía de uso

Los nombres de menú de GiD van en inglés; los del problemtype, en español.

## Flujo de trabajo
1. Dibuja o importa las superficies medias de las piezas.
2. Crea un grupo por pieza, y los que necesites para velocidades, masas y paredes.
3. Rellena el árbol de datos.
4. Malla con triángulos o cuadriláteros lineales. Si cambias los grupos después de mallar, vuelve a mallar.
5. Guarda el modelo y pulsa **Calculate > Calculate** (F5).
6. Al terminar, **Files > Postprocess**.

## Árbol de datos
| Apartado | Qué se indica | Notas |
|---|---|---|
| Unidades | unidad de la geometría | mm al empezar. Compruébala antes de calcular |
| Análisis | tiempo final, hilos | |
| Materiales | densidad, E, Poisson, a, b, n | tensión = a + b · (def. plástica)^n. Duplica "Acero" para crear otro |
| Propiedades | espesor, puntos de integración | duplica "Lamina" para otro espesor |
| Parts | grupo, propiedad, material | todos los elementos tienen que estar en una sola Part |
| Condiciones iniciales > Velocidad | Vx, Vy, Vz del grupo | |
| Masas > Masa añadida | masa total del grupo o de cada nodo | la total se reparte por igual entre los nodos |
| Paredes rígidas > Plano rígido | punto, normal, distancia de búsqueda | plano infinito, fijo y sin rozamiento |
| Salidas | intervalos y campos | el desplazamiento se guarda siempre |

En una pared rígida, el grupo son los nodos que pueden tocarla y la normal apunta hacia la pieza. Además del grupo,
cuentan los nodos que están a menos de la distancia de búsqueda.

## Ejemplo: tubo contra una pared
Tubo cuadrado de acero de 80 x 80 x 240 mm y 1,5 mm de espesor, con 100 kg en el extremo superior, que choca a 10 m/s.

1. **Geometría.** Con **Geometry > Create > Straight line** une los puntos `0,0,1`, `80,0,1`, `80,80,1` y `0,80,1`, y
   cierra el cuadrado en el primero. Con **Utilities > Copy** copia las 4 líneas con una traslación de `0,0,240` y
   extrusión a superficies. Quedan 4 superficies.
2. **Grupos.** `tubo`: las 4 superficies. `extremo`: las 4 líneas de arriba.
3. **Árbol.** Lo que no aparece aquí se deja como está.
   - Parts: grupo `tubo`, propiedad `Lamina`, material `Acero`.
   - Velocidad: grupo `tubo`, Vz = -10 m/s.
   - Masa añadida: grupo `extremo`, total del grupo, 100 kg.
   - Plano rígido: grupo `tubo`, punto 0,0,0, normal 0,0,1, distancia de búsqueda 2 mm.
4. **Malla.** Elemento cuadrilátero (**Mesh > Element type > Quadrilateral**) y malla estructurada
   (**Mesh > Structured > Surfaces > Assign number of divisions to surface lines**): 10 divisiones en las líneas
   horizontales y 30 en las verticales. Al mallar deben salir 1240 nodos y 1200 elementos.
5. **Calcular y ver los resultados.** Son 11 pasos, de 0 a 10 ms. Tarda menos de un minuto.

En Windows da un acortamiento máximo de 73,9 mm, una deformación plástica de 0,95 y un von Mises de 0,54 GPa; en Linux, 73,3 mm, 0,95 y 0,54 GPa.
`tests/test_problemtype_guia.py` ejecuta este mismo ejemplo sin ventanas.

Tus valores pueden variar: este tubo es perfecto y pandea según el redondeo. Con solo cambiar el orden de los elementos
el resultado cambia hasta un 14 %; con una imperfección de 1 mm deja de ocurrir ([detalles](fase0_windows.md)). Tampoco
hay autocontacto, así que los pliegues pueden atravesarse.

## Ficheros del cálculo
En la carpeta del modelo. El nombre del caso es el del modelo, con `_` en lugar de espacios, acentos y otros símbolos.

| Fichero | Contenido |
|---|---|
| `<caso>_0000.rad`, `<caso>_0001.rad` | entrada del Starter (modelo) y del Engine (control) |
| `<caso>_0000.out`, `<caso>_0001.out` | listados del Starter y del Engine |
| `<caso>T01` | historias de las paredes, en el formato del solver; GiD no las lee |
| `<caso>A001`, `A001.vtk`... | un paso de resultados cada uno; se pueden borrar tras el cálculo |
| `<modelo>.post.msh`, `<modelo>.post.res` | resultados para GiD |
| `<modelo>.log`, `.err`, `.warn` | salida, errores y avisos del cálculo |

## Problemas frecuentes
| Mensaje | Qué hacer |
|---|---|
| No encuentro OpenCourant | Elige la carpeta en **Calculate > Carpeta de OpenCourant...** |
| Hay N elementos de la malla que no están en ninguna Part | Añade sus superficies a un grupo con Part |
| El elemento N está en dos Parts | Una superficie está en dos grupos usados en Parts |
| La Part (o el grupo) no tiene elementos (o nodos) | Vuelve a mallar: el grupo cambió después de la malla |
| La malla es cuadrática | Mesh > Quadratic type > Normal, y malla de nuevo |
| Starter con errores | Mira `<caso>_0000.out`: el solver explica allí el motivo |
| Engine no termino bien | Mira `<caso>_0001.out` |
