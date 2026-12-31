# Problemtype de GiD para OpenCourant

Prepara modelos de láminas en [GiD](https://www.gidsimulation.com), los calcula con
[OpenCourant](https://github.com/OpenCourant/OpenCourant) (FEM explícito, fork comunitario de OpenRadioss) y abre los
resultados en el postproceso de GiD.

![Tubo cuadrado contra una pared rígida: deformación plástica a los 10 ms](docs/img/tubo.png)

**Versión 0.1, en desarrollo.** Sirve para láminas que chocan contra paredes rígidas planas. Todavía no hay contacto
entre piezas, sólidos, fijaciones ni cargas.

## Qué incluye
- Láminas de 3 y 4 nodos, repartidas en Parts (grupo + propiedad + material).
- Material Johnson-Cook, sin efecto de velocidad de deformación ni de temperatura.
- Velocidad inicial, masa añadida (total o por nodo) y paredes rígidas planas.
- Datos en cualquier unidad de GiD; el modelo se escribe siempre en kg, mm y ms.
- Resultados: desplazamiento, velocidad, von Mises y deformación plástica.

## Requisitos
- GiD 18.2 o posterior (probado con 18.2.0-IR).
- OpenCourant para tu sistema, de su [página de descargas](https://github.com/OpenCourant/OpenCourant/releases)
  (probado con `latest-20261005` y `latest-20261011`). No se distribuye aquí.

No hace falta instalar Python: se usa el que trae GiD (en Linux, si no lo encuentra, el `python3` del sistema).

## Instalación
1. Descomprime OpenCourant donde quieras.
2. Descarga este repositorio y copia la carpeta `opencourant.gid` en la carpeta `problemtypes` de GiD.
3. En GiD, elige el tipo de problema en **Data > Problem type > opencourant**.
4. En **Calculate > Carpeta de OpenCourant...** indica la carpeta que contiene `exec` y `hm_cfg_files`. Se guarda para
   las siguientes veces.

La [guía de uso](docs/guia.md) explica el árbol de datos y monta el tubo de la imagen paso a paso.

## Qué está probado
| | Windows 11 | Linux (Ubuntu 24.04) |
|---|---|---|
| Cálculo y conversión de resultados | sí | sí |
| Montar, escribir, calcular y leer resultados en GiD, sin ventanas | sí | no |
| Manejo de las ventanas de GiD | no | no |

## Documentación
- [Guía de uso](docs/guia.md): árbol, ejemplo, ficheros y problemas frecuentes.
- [Desarrollo y pruebas](docs/desarrollo.md): cómo está hecho y cómo ejecutar los tests.
- [Diseño y fases](docs/diseno.md), [formato .rad comprobado](docs/formato_rad.md).
- Informes: [fase 0, cadena de cálculo](docs/fase0_windows.md); [fase 1, problemtype de láminas](docs/fase1.md).

## Licencia
Este repositorio no declara todavía una licencia. OpenCourant es un programa aparte, con licencia AGPL v3.
