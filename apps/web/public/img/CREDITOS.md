# Créditos de imágenes

## Fotos reales pendientes (#128, 2026-11-30)

El issue #128 pide sustituir cada imagen `*-ia.webp` por una foto real de la
estación, el prototipo o los ranchos, tomada por el equipo (`.webp`, máximo
200 KB). Al 2026-11-30 el equipo todavía no ha entregado fotos reales, así que
estas imágenes se conservan como están y siguen marcadas como ilustración
generada con IA. Al llegar cada foto: reemplazar el archivo, mover su fila a
una tabla de fotografías propias con autor y fecha, y borrar la fila de aquí.

| Archivo | Uso | Foto real que la sustituye | Estado |
|---|---|---|---|
| `home-paisaje-ia.webp` | Portada y pantalla de inicio de sesión | Rancho o corral donde se instala la estación | Pendiente, se conserva la actual |
| `home-corral-ia.webp` | Registrada en `src/img/index.js`, sin uso en la home hoy | Manejo del ganado en el corral o la manga | Pendiente, se conserva la actual |
| `home-consulta-ia.webp` | Registrada en `src/img/index.js`, sin uso en la home hoy | Consulta de pesajes en el celular, en campo | Pendiente, se conserva la actual |
| `home-corral-v2-ia.webp` | Beneficios y fondo de Cómo funciona | Estación instalada en la manga | Pendiente, se conserva la actual |
| `mqb-atras-ia.webp` | Carrusel | Animales en el corral | Pendiente, se conserva la actual |
| `mqb-venta-ia.webp` | Carrusel | Pesaje en la báscula | Pendiente, se conserva la actual |
| `mqb-equipo-ia.webp` | Carrusel | Prototipo de la estación (gabinete y lector) | Pendiente, se conserva la actual |
| `mqb-comprador-ia.webp` | Carrusel | Lote pesado listo para venta | Pendiente, se conserva la actual |

## Carrusel "Más que una báscula" (2026-10-27)

Cuatro ilustraciones generadas con Codex CLI (image_gen) para el carrusel de la
propuesta K. Salen en 1672 × 941 y se reescalaron a WebP 1920 × 1080, calidad 80.
Prompts finales en [carrusel-prompts.md](../../../../docs/design/home/carrusel-prompts.md).
El carrusel muestra "Ilustración generada con IA" sobre la imagen.

| Archivo | Origen | Dimensiones | Uso |
|---|---|---|---|
| `mqb-atras-ia.webp` | Codex image_gen, generación para Fierro | 1920 × 1080 | Animales que se quedan atrás |
| `mqb-venta-ia.webp` | Codex image_gen, generación para Fierro | 1920 × 1080 | Peso de venta |
| `mqb-equipo-ia.webp` | Codex image_gen, generación para Fierro | 1920 × 1080 | Tu equipo te avisa |
| `mqb-comprador-ia.webp` | Codex image_gen, generación para Fierro | 1920 × 1080 | Lista para el comprador |

## Recursos generados para el nuevo home (2026-09-23)

Revisión de la lámina 02: `home-corral-v2-ia.webp`, 1448 × 1086, generado con
OpenAI image_gen y optimizado a WebP. Uso: tarjeta Durante el pesaje y fondo de
Cómo funciona. Ilustración, no fotografía documental. Prompt y contexto en
[corral-v2-prompt.md](../../../../docs/design/home/corral-v2-prompt.md).
El teléfono de la segunda tarjeta es HTML con datos de ejemplo y reutiliza el
paisaje generado como fondo; no es una captura de datos de clientes.

| Archivo | Origen | Dimensiones | Uso |
|---|---|---|---|
| `home-corral-v2-ia.webp` | OpenAI image_gen, revisión para Fierro | 1448 × 1086 | Corral y banda de pasos |
| `home-paisaje-ia.png` | OpenAI image_gen, generación para Fierro | 1536 × 1024 | Paisaje de portada |
| `home-corral-ia.png` | OpenAI image_gen, generación para Fierro | 1536 × 1024 | Contexto de manejo en corral |
| `home-consulta-ia.png` | OpenAI image_gen, generación para Fierro | 1536 × 1024 | Consulta del celular |

El archivo home-paisaje-ia.webp es un derivado WebP optimizado (1536 × 1024) del PNG de paisaje para servirlo en la portada.
Los archivos home-corral-ia.webp y home-consulta-ia.webp son derivados WebP optimizados de sus PNG para la sección Beneficios.

Son ilustraciones fotorrealistas generadas por IA, no fotografías documentales
ni imágenes de clientes. No se les atribuye una licencia Creative Commons.
Conservar la indicación de imagen ilustrativa al publicarlas. Los originales
previos no se reemplazaron. Prompts y guía de integración:
[inventario](../../../../docs/frontend-home-images.md) y
[prompts](../../../../docs/design/home/image-prompts.json).

## Fotografías y recursos anteriores

Trazabilidad de cada archivo en `apps/web/public/img/`. Licencia verificada por
imagen (metadatos `extmetadata` de Wikimedia Commons), no por el sitio de
origen. Descarga del 2026-09-05.

Son imágenes de licencia libre de uso temporal: la expectativa es sustituirlas
por fotografía propia de Fierro. Sustituir una es editar su entrada en
[`apps/web/src/img/index.js`](../../src/img/index.js) y borrar el archivo —
esta tabla debe actualizarse en el mismo cambio.

| Archivo | Fuente | URL original | Autor | Licencia | Fecha de descarga |
|---|---|---|---|---|---|
| `home-hero.webp` | Wikimedia Commons | https://commons.wikimedia.org/w/index.php?curid=146759986 | Bernard Gagnon | CC0 1.0 | 2026-09-05 |
| `seccion-corral.webp` | Wikimedia Commons (Library of Congress) | https://commons.wikimedia.org/w/index.php?curid=31267700 | Russell Lee | Public domain | 2026-09-05 |
| `seccion-manga.webp` | Wikimedia Commons (Flickr) | https://commons.wikimedia.org/w/index.php?curid=40214455 | Sadie_Girl | CC BY 2.0 | 2026-09-05 |
| `seccion-arete.webp` | Wikimedia Commons (Flickr) | https://commons.wikimedia.org/w/index.php?curid=87440060 | Loren Kerns | CC BY 2.0 | 2026-09-05 |
| `seccion-hato.webp` | Wikimedia Commons (Flickr) | https://commons.wikimedia.org/w/index.php?curid=129817085 | dany13 | CC BY 2.0 | 2026-09-05 |
| `animal-sin-foto.webp` | Wikimedia Commons (NIH BioArt) | https://commons.wikimedia.org/w/index.php?curid=178924310 | Ryan Kissinger, NIAID | Public domain | 2026-09-05 |

## Notas por archivo

- **home-hero.webp** — Brahman cattle in Costa Rica.jpg (4051×2701, 2023-01-30).
  Convertida a WebP 1600×1067. CC0: sin atribución obligatoria.
- **seccion-corral.webp** — Cattle in corral waiting to be weighed before being
  trailed to railroad, 1a35023v.jpg (1024×805, septiembre 1942, FSA/Office of
  War Information vía Library of Congress). Recortada para quitar el marco de
  la diapositiva; WebP 804×626. Dominio público.
- **seccion-manga.webp** — Squeeze chute (5988549063).jpg (800×576, 2011-07-29,
  Flickr, https://creativecommons.org/licenses/by/2.0). Reconvertida a WebP sin
  recorte. **CC BY 2.0 exige atribución visible en la página.**
- **seccion-arete.webp** — Ear tagging with a cattle crush 2 (7277371954).jpg
  (3872×2592, 2012-05-26, Flickr, https://creativecommons.org/licenses/by/2.0).
  Recortada (quedó 1060×707) para descartar residuos fuera de escena;
  **CC BY 2.0 exige atribución visible en la página.**
- **seccion-hato.webp** — DSC00234 Brasil Pantanal Cowboys Herding Zebu Cattle
  on Miranda (15522881708).jpg (3292×2398, 2013-09-11, Flickr,
  https://creativecommons.org/licenses/by/2.0). Reconvertida a WebP 1200×874.
  **CC BY 2.0 exige atribución visible en la página.**
- **animal-sin-foto.webp** — Dairy Cow Silhouette (NIH BioArt 100 - 628685).png
  (1608×1258, 2024-09-26, cortesía de NIAID, dominio público como obra del
  gobierno federal de EE. UU.). Conserva canal alfa; WebP 640×500.

## Atribución visible (pendiente de integración)

Tres imágenes son CC BY 2.0 (`requiereAtribucion: true` en el índice). Su
crédito completo está aquí y en el índice, y debe renderizarse junto a la
imagen cuando los componentes las integren (ticket #36). Las CC0 y dominio
público no la exigen.

## Prohibido

- Agregar imágenes sin su fila en esta tabla y su entrada en el índice.
- Descargar de resultados de búsqueda de imágenes (licencia no verificable).
- Licencias NC, ND o ShareAlike: el producto es comercial y las derivadas
  (WebP, recortes) complican el cumplimiento.
