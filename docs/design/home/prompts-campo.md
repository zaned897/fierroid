# Prompts de campo — lote de regeneración (#155, #156)

Fecha: 2026-11-30. Guía: [guia-visual-campo.md](guia-visual-campo.md).
Estado: **prompts listos, imágenes sin generar.** El agente que redactó esto no
tenía herramienta de generación; las tomará un agente con `image_gen` (por
ejemplo Codex). Al generar: primero las muestras marcadas (★), visto bueno del
dueño, luego el resto.

## Qué se queda y qué se regenera

Revisión visual de cada archivo de `apps/web/public/img/` (excepto la silueta
`animal-sin-foto`). «Personas» aplica las reglas de #156; «Campo» las de #155.

| Imagen | Dónde se usa | Personas (#156) | Campo y luz (#155) | Decisión |
|---|---|---|---|---|
| `home-paisaje-ia` | Portada (`Home.jsx`), fondo de `TelefonoConsulta`, `Login.jsx` | Sin personas | Encinos, potrero verde y sierra boscosa: se lee centro/sur o España, no norte semiárido | **Se regenera** ★ |
| `home-corral-v2-ia` | Banda de pasos (fondo CSS de Cómo funciona) y tarjeta de Beneficios | Cumple: sobre el hombro, sombrero de palma gastado, no mira a cámara | Cerro boscoso y muro de piedra: aceptable pero poco semiárido; luz limpia | **Se regenera** (banda de pasos) |
| `mqb-atras-ia` | Carrusel 1 | Sin personas | Contraluz dorado y arboleda verde: hora dorada de catálogo | **Se regenera** ★ |
| `mqb-venta-ia` | Carrusel 2 | Sin personas | Amanecer dorado saturado, corral de engorda limpio | **Se regenera** |
| `mqb-equipo-ia` | Carrusel 3 | Cumple: de espaldas, sombrero de palma, mezclilla gastada | Paisaje correcto (Zacatecas) pero puesta de sol en cuadro | **Se regenera** (solo la luz) |
| `mqb-comprador-ia` | Carrusel 4 | No cumple: atuendo western de catálogo (chaparreras de cuero, texanas nuevas) | Montañas nevadas y bosque de pino, contraluz dorado | **Se regenera** |
| `seccion-hato` | Visión (`VisionPremium.jsx`) | Cumple: vaquero a caballo de perfil, lejano | Fotografía real del Pantanal (Brasil), vegetación tropical | **Se queda por ahora**: la máscara YOLO de la sección está trazada sobre esta foto exacta; cambiarla exige rehacer la detección. Sustituir con foto real (#128) |
| `home-corral-ia` | Solo en el catálogo, no se pinta | No cumple del todo: camisa nueva planchada, pose limpia | Arboleda verde, corral impecable | **Se regenera solo si vuelve a usarse** |
| `home-consulta-ia` | Solo en el catálogo, no se pinta | Cumple: sentado, de espaldas | Pasto verde de potrero húmedo | **Se queda** (sin uso en el home) |
| `home-hero` | Fondos CSS fuera de la portada (`.marca`, `.cierre-hero`) | Sin personas | Brahman en trópico (Costa Rica) | **Se queda** (fuera del home visible) |
| `seccion-corral`, `seccion-manga`, `seccion-arete` | Solo en el catálogo, no se pintan | Caras visibles y una niña en `seccion-manga` | Fotos documentales de EE. UU. | **Se quedan** (sin uso en el home; no usarlas sin revisar) |

## Encabezado común

Se antepone a cada prompt:

```text
Photorealistic documentary photograph, not an ad. Working cattle ranch in the semi-arid highlands of northern Mexico (Zacatecas / Durango / Chihuahua): mesquite, huizache, nopal cactus, dry yellowed grassland, ochre soil with loose stones, low hills and a distant bluish sierra, wide sky. Real daylight: midday with short hard shadows, or afternoon with dust in the air. NO golden hour, no sun in frame, no backlight haze, no studio light. Natural, slightly warm-neutral color (about 5500 K), restrained saturation, fine light film grain. Worn galvanized-pipe and weathered-plank corrals with rust and dents, barbed wire on mesquite posts, concrete water troughs, dirt and manure in the pens. Cattle: Brahman/Indubrasil crosses, Charolais, Angus, Beefmaster, Brangus, anatomically correct, dusty, plain yellow ear tags without numbers. People, if any: seen from behind, distant profile or seated, working or resting, never looking at the camera, no posed smiles; ordinary ranch folk of varied ages and normal builds wearing worn palm-straw hats or faded caps, long-sleeve work shirts, vests, dusty boots, used hands and clothes. No text, logos, brands, numbers, readable screens, futuristic or glowing electronics, snow-capped mountains, pine forest, lush green lawn, tropical plants or white ranch fences.
```

## Prompts por imagen

### ★ Portada — `home-paisaje-ia` (1536 × 1024 o mayor, 3:2)

Va a sangre detrás del título (abajo a la izquierda) y la tarjeta de pesaje
(abajo a la derecha). Necesita cielo y suelo tranquilos donde se apoya el texto.

```text
Wide landscape 3:2. A modest working ranch on the dry plains of Zacatecas at midday: a small herd of Charolais-cross and Brahman-cross cattle grazing sparse dry grass among scattered mesquite and nopal, a pipe corral and a concrete trough in the middle distance, low hills and a pale bluish sierra far away, big clear sky with high thin clouds in the upper 40 percent. Lower-left quarter is calm open ground (dry grass and soil) so white text can sit over it; no tall subject in the lower right corner. Animals and corral in the central band. No people.
```

### Banda de pasos — `home-corral-v2-ia` (1448 × 1086, 4:3)

Fondo de Cómo funciona (se recorta a la derecha bajo un degradado verde) y
tarjeta de Beneficios.

```text
Landscape 4:3. Over-the-shoulder from behind: a middle-aged rancher in a sweat-stained palm-straw hat and faded long-sleeve work shirt, occupying the left third, stands outside a rusty galvanized-pipe handling chute looking down at a phone held at waist height, screen turned away. In the chute on the right, a calm Brangus cow with a plain yellow ear tag, head and shoulders clearly visible. Dusty pen floor, mesquite and dry hills behind. Afternoon light with dust in the air. He is consulting records, not scanning the animal.
```

### ★ Carrusel 1 — `mqb-atras-ia` (1920 × 1080, 16:9)

```text
Wide 16:9. A single thinner Brahman-cross steer standing slightly apart from a calm group in soft focus behind it, inside a worn plank-and-pipe corral, plain yellow ear tag. Subject in the right half; left 40 percent is quiet, darker fence and shadowed ground so white text can sit over it. Midday light with short shadows under the animals, dry mesquite beyond the fence. No people.
```

### Carrusel 2 — `mqb-venta-ia` (1920 × 1080, 16:9)

```text
Wide 16:9. A uniform lot of healthy finished Charolais-cross and Angus steers in a dusty pipe pen, seen from fence height, a weathered loading ramp and a work pick-up truck in the background. Afternoon light with dust in the air, not golden. Animals in the right two thirds; left third darker and simple. No people.
```

### Carrusel 3 — `mqb-equipo-ia` (1920 × 1080, 16:9)

Mantener la composición actual; cambiar solo la luz.

```text
Wide 16:9. A rancher seen from behind, face not visible, worn palm-straw hat, faded denim shirt and leather belt, standing by a dry-stone corral wall and an old mesquite-wood gate; a small herd of criollo and Charolais-cross cattle grazes beyond among huizache and nopal, distant blue sierra. On a corral post a small plain gray weatherproof box with a short antenna; he holds a phone at chest height with the screen turned away. Mid-afternoon daylight, sun high and out of frame, no sunset. Subject in the right half; left 40 percent calm land and sky.
```

### Carrusel 4 — `mqb-comprador-ia` (1920 × 1080, 16:9)

```text
Wide 16:9. Two ordinary ranchers of different ages seen from behind, leaning on a weathered plank fence, one in a faded cap and work vest, the other in a worn palm hat and long-sleeve shirt, one holding a phone at waist height with the screen turned away; ahead of them a pen of mixed Brahman-cross and Charolais cattle, a concrete trough, dry hills and mesquite beyond. Midday light. People in the right half; left side shaded fence and soft background. No chaps, no rodeo outfit.
```

## Al integrar cada imagen nueva

1. WebP a la medida indicada, ≤ 200 KB, y variante `-800.webp` de 800 px de
   ancho (ver «Entrega técnica» en la guía).
2. Actualizar `alt` y `srcset` en `apps/web/src/img/index.js` (y `width`/`height`
   si cambian).
3. Fila nueva en `apps/web/public/img/CREDITOS.md` con origen, fecha y prompt.
4. Capturas 375 px y 1440 px antes/después.
