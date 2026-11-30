# Guía visual de campo — imágenes del home

Aprobada en los issues #155 (campo y luz) y #156 (personas), épica #151.
Aplica a toda imagen del home, generada con IA o fotografía. Prompts por imagen:
[prompts-campo.md](prompts-campo.md).

## Región

Ranchos típicos de **Zacatecas, Sonora, Chihuahua, Durango** y otros estados
ganaderos del norte y centro-norte de México. Si la escena podría ser Texas,
Montana, España o el trópico, no sirve.

- **Paisaje semiárido:** mezquite, huizache, nopal, gobernadora, pastizal seco
  o amarillento, suelo ocre o pardo con piedra suelta, lomeríos y sierra azulada
  al fondo, cielo amplio. Verde solo el de temporal, nunca pasto de jardín.
- **Prohibido:** montañas nevadas, bosque de pino, potrero verde intenso,
  vegetación tropical, palmas, cercas blancas de rancho estadounidense.

## Instalaciones

Corrales de tubo galvanizado o pintado (con óxido y golpes) y de tabla gastada;
manga de trabajo de tubo; cerca de alambre de púas en postes de mezquite;
bebederos de concreto; puertas de tubo con cadena; camionetas de trabajo
(pick-up con polvo y abolladuras). Corral con estiércol, huellas y tierra
removida: nada de corrales recién barridos.

## Ganado

Cruzas cebuínas (Brahman, Indubrasil), Charolais y sus cruzas, Angus, Beefmaster,
Brangus, algún Hereford. Anatomía correcta: cuatro patas, cuernos o mochos
coherentes, orejas y papada de cebú cuando toca. Condición corporal variada y
creíble, con polvo. Arete amarillo liso, sin número legible.

## Luz y color

- Luz de día real: **mediodía** con sombras cortas y duras, o **tarde con polvo**
  en suspensión. Cielo despejado o con nubes altas.
- **Nada de "hora dorada" de catálogo**, contraluces dramáticos, soles en
  cuadro, niebla cinematográfica ni luz de estudio.
- Color natural, saturación contenida. Mismo tratamiento en todas: temperatura
  ligeramente cálida y neutra (≈ 5 500 K), sin virajes naranja/verde-azulado,
  grano fino ligero.

## Personas (#156)

1. **De espaldas, de perfil lejano o sentadas**, trabajando o descansando: en la
   manga, arriba del corral, en la camioneta, revisando el celular bajo una
   sombra. Nunca mirando a cámara, sin sonrisas posadas, sin poses de catálogo.
2. **Ropa y equipo de trabajo real:** sombrero de palma o gorra gastada, camisa
   de manga larga, chaleco, botas con tierra; manos y ropa con uso. Sin ropa
   nueva planchada, sin chaparreras de rodeo ni atuendo western de disfraz.
3. **Gente común de rancho:** edades variadas, complexiones normales; no modelos.
4. El celular, si aparece, con la pantalla hacia fuera de cámara o ilegible.

## Producto y honestidad

- Sin texto, logos, marcas, números ni pantallas legibles en la imagen.
- Sin electrónica futurista ni luces de neón. Si aparece la estación, es una caja
  gris sencilla en un poste.
- Pie «Imagen ilustrativa generada con IA» donde se use una imagen generada.

## Entrega técnica

- WebP (AVIF opcional), **≤ 200 KB** cada archivo; variante de 800 px de ancho
  para `srcset` en celular.
- Peso total de `public/img/*.webp` igual o menor que antes del cambio.
- Registrar origen, fecha y prompt en `apps/web/public/img/CREDITOS.md` y
  actualizar `width`/`height`/`alt`/`srcset` en `apps/web/src/img/index.js`.
- Primero 2–3 muestras (portada + una del carrusel) para visto bueno del dueño;
  luego el lote completo.
