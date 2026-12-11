# ¿Quién se encarga del diseño? (#122)

Estado: **propuesta para que decida el dueño**. Este documento no nombra a nadie ni cierra el issue
por su cuenta: los criterios de aceptación de #122 (dueño nombrado y asignado, presupuesto y fecha
acordados) son decisiones de zaned897.

## Problema

Hoy el diseño (home, carrusel, favicon, imágenes) sale de agentes de IA y de revisiones sueltas.
Las últimas rondas del favicon se juzgaron de mala calidad: trazos con errores y colores sin
coherencia. Falta **una persona responsable** que decida lo visual y entregue archivos finales.

## Qué entrega el dueño de diseño

| Entregable | Detalle | Dónde queda |
|---|---|---|
| **Marca (#121)** | Logo final en SVG con variantes clara y oscura, favicon e ícono de la PWA, y una guía de marca de una página: paleta, tipografías, tono de voz y usos correctos e incorrectos | `docs/design/` y `apps/web/public/` |
| **Sistema de UI de la PWA** | Colores, tipografía, espaciado y radios como *tokens*; componentes base (botón, tarjeta, tabla, aviso); una revisión visual de cada PR de UI antes del merge | `apps/web/src/` (estilos) + guía en `docs/design/` |
| **Imágenes del home** | Criterio de qué fotos van y cuáles no, y aprobación final. Parte de la guía de campo del PR #219 | `apps/web/public/img/` |

## Opciones

| | A. Alguien del equipo | B. Freelance (marca + UI) | C. Estudio o agencia para la marca; el equipo lleva la UI |
|---|---|---|---|
| Quién | Miguel o Arturo, con horas fijas por semana | Un diseñador independiente, por proyecto (marca) y por horas (UI) | Un estudio de branding para la marca; la UI queda como en A |
| Costo | Sin pago extra; cuesta **horas** (propuesta: 6–8 h/semana) que dejan de ir a mecánica y campo | Logo e identidad en México: **$4,000–28,000 MXN** según experiencia (Cronoshare). UI por hora: desde ~$70–120 MXN/h (diseño gráfico general, Cronoshare) hasta perfiles senior de UI que publican **USD 38/h** (Fiverr) | Estudios de branding en CDMX listados en Clutch: proyecto mínimo de **USD 5,000+**, con tarifas de **USD 50–99/h**. Más las horas internas de la UI |
| Tiempo a la 1.ª entrega (estimado) | 3 semanas para logo y guía, sin experiencia previa en marca | 2–3 semanas para los primeros conceptos de logo; 4–6 semanas para la marca completa | 6–10 semanas (estos procesos incluyen investigación y estrategia) |
| A favor | Conoce el producto y el repo; cambia rápido; sin compras | Calidad de especialista justo donde falló (logo y favicon); costo acotado por contrato | Lo más completo: naming, estrategia y marca |
| En contra | No hay un especialista en marca; el problema del favicon puede repetirse | Hay que escribirle un buen brief y revisar su trabajo; la UI necesita contexto del repo | Caro para la etapa actual (antes de vender); la UI sigue sin dueño |

Los rangos de precio son de mercado, para comparar, y no son cotizaciones: falta pedir presupuesto real.

## Recomendación: mixto (B para la marca, A para la UI)

1. **Marca (#121) con un freelance**, como proyecto cerrado con presupuesto máximo. Es justo lo que
   falló con agentes de IA (logo y favicon) y se hace una vez.
2. **UI y día a día con alguien del equipo**, con horas fijas. La PWA cambia en cada PR, así que
   quien decide necesita conocer el repo y responder rápido. El que más ha movido lo visual en los
   últimos PRs es Miguel (home, imágenes y portada: #209–211, #219 y #220); por eso es el candidato
   natural, si el dueño está de acuerdo y le libera horas.
3. **La agencia, no por ahora.** Se puede retomar cuando el nombre comercial (#121) y las ventas lo
   justifiquen.

**Presupuesto máximo propuesto para la marca: $25,000 MXN.** Cabe dentro del rango de mercado para
una identidad con manual (Cronoshare reporta $4,000–28,000 MXN) y deja margen para pedir algo mejor
que un logo genérico. El dueño lo ajusta.

**Primera entrega propuesta:** 3 conceptos de logo 2 semanas después de firmar.

## Brief de una página (para el freelance)

> **Proyecto:** identidad de marca para Fierro, un sistema de pesaje de ganado con estación en la
> manga (Raspberry Pi, báscula y lector de aretes) y una app web para el ganadero.
>
> **Para quién:** ganaderos del norte de México. Se usa en el corral, a pleno sol, desde el celular.
>
> **Personalidad:** campo real, confiable, sin adornos. Herramienta de trabajo, no gadget.
>
> **Entregables:**
> 1. 3 conceptos de logo y 2 rondas de ajustes sobre el elegido.
> 2. Logo final en SVG (horizontal y símbolo), variantes clara y oscura, y versión de una tinta.
> 3. Favicon e ícono de la app (16, 32, 180 y 512 px) que se lean a tamaño chico.
> 4. Guía de una página: paleta (con contraste AA sobre blanco y oscuro), tipografías con licencia
>    libre para web, tono de voz y usos correctos e incorrectos.
>
> **Insumos:** el home actual, las rondas de favicon anteriores (R y U) como referencia de lo que
> *no* funcionó, y la relación con Bitelemetric por decidir (#121).
>
> **Restricciones:** archivos fuente editables; cesión de derechos al terminar; tipografías y
> recursos con licencia comercial.
>
> **Presupuesto máximo:** $25,000 MXN (por confirmar). **Fecha:** primeros conceptos en 2 semanas.

## Cómo elegir candidatos (pendiente)

Este documento **no propone personas**: elegir a quién se contacta le toca al dueño. Proceso sugerido:

1. Publicar el brief en 1 o 2 plataformas con perfiles de México (Workana, Upwork o Behance) o
   pedir recomendaciones.
2. Pedir portafolio a 2–3 candidatos. Se busca: al menos una marca de producto industrial, agro o
   herramienta, logos que funcionen a 16 px y archivos SVG limpios.
3. Calificar del 1 al 5 en: calidad del portafolio, ajuste al brief, precio, plazo y comunicación.
4. Una prueba pagada chica (por ejemplo, solo el favicon) antes del proyecto completo, si el dueño
   lo prefiere.

## Lo que decide el dueño (criterios de #122)

- [ ] Opción A, B, C o la mixta recomendada.
- [ ] Quién es el dueño de diseño y asignarle en GitHub este issue y #121.
- [ ] Presupuesto máximo y fecha de la primera entrega.
- [ ] Si se contrata freelance: a qué candidatos contactar.

## Fuentes

- Precio de un logo en México ($4,000–28,000 MXN): https://www.cronoshare.com.mx/cuanto-cuesta/diseno-logotipo
- Diseño gráfico por hora ($70–120 MXN): https://www.cronoshare.com.mx/cuanto-cuesta/servicio-diseno-grafico
- Ejemplo de tarifa publicada por un perfil senior de UI en México (USD 38/h); es solo una referencia de precio, no un candidato: https://es.fiverr.com/macanduaga
- Estudios de branding en CDMX (proyecto mínimo USD 5,000+, USD 50–99/h): https://clutch.co/mx/agencies/branding/corporate/mexico-city

Consultado el 2026-12-02.
