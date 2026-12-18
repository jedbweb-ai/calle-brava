# Tapas de los cómics de Calle Brava (para generar con ChatGPT)

Cuando agarrás un cómic en el juego aparece una carta con la tapa. Hoy la tapa es un dibujo simple pintado por el juego.
Si en esta carpeta existe un archivo `N.jpg` (N = número del cómic, por ejemplo `1.jpg`), el juego muestra ese dibujo en la carta.

## La forma rápida

Abrí `prompts.html` (en la web: https://jedbweb-ai.github.io/calle-brava/comics/prompts.html): tiene los 120 prompts listos, se copian de a varios por vez y marca cuáles ya hiciste.

## Formato de cada imagen

- Vertical, proporción 5:7 (por ejemplo 660 × 920 px), en JPG, de menos de 150 KB.
- Nombre del archivo: el número del cómic (`1.jpg`, `2.jpg`, … `120.jpg`). El número sale en la carta del juego y en la lista de la Pausa.

## Prompt base (copiar y cambiar lo que está entre corchetes)

> Tapa de historieta de superhéroes, vertical 5:7, estilo cómic clásico de kiosco de los años 80: tinta gruesa, colores planos y saturados, trama de puntos, rayos de acción de fondo.
> Arriba, el título en letras grandes de historieta: "[TÍTULO DEL HÉROE]". Abajo, una franja roja con el texto "CONTRA [VILLANO]". En una esquina, un círculo blanco que dice "N.º [NÚMERO]".
> En el centro, [DESCRIPCIÓN DEL HÉROE] en pose heroica, enfrentando a [DESCRIPCIÓN DEL VILLANO]. De fondo, una calle de barrio de una ciudad sudamericana.
> Personajes totalmente originales: no deben parecerse a ningún superhéroe ni villano existente de cómics o películas, ni llevar logos, emblemas o trajes reconocibles. Sin marcas ni logos reales. Todos los personajes son adultos.
> Tono simpático y de humor, apto para todo público.

## Ejemplos (los primeros números)

| N.º | Título | Contra | Idea del héroe | Idea del villano |
|---|---|---|---|---|
| 1 | EL HOMBRE MOSCA | EL DOCTOR CALAMAR | hombre con traje verde, antiparras enormes de mosca y alitas transparentes | científico con casco de pecera y brazos de goma tipo tentáculos |
| 2 | CAPITÁN BARRIO | LA CALAVERA NARANJA | héroe de celeste y blanco con una tapa de olla como escudo | villano de traje con máscara de calavera naranja |
| 3 | EL HOMBRE DE CHAPA | EL MANDARINO | armadura hecha de chapas y remaches, plateada y naranja | mago con capa y diez anillos con forma de gajos de mandarina |
| 4 | LA MOLE VIOLETA | LA ABOMINABLE SUEGRA | gigante forzudo de piel violeta con el pantalón roto | señora gigante y furiosa con ruleros y palo de amasar |
| 5 | TRONADOR, EL DEL MARTILLO | LOCO KI | forzudo rubio con un martillo de carpintero enorme que tira rayos | bromista flaco de traje verde con casco de dos cuernos torcidos |
| 12 | SÚPER MATE | LEX CALVO | héroe con capa verde y un mate gigante en el pecho, bombilla como lanza | millonario pelado con traje y un robot de oficina |
| 16 | GARRAS DE LOBIZÓN | DIENTES DE YACARÉ | hombre lobo petiso y peludo con garras, camisa a cuadros | forzudo con mandíbula metálica de yacaré |
| 18 | EL INCREÍBLE CARPINCHO | EL YAGUARETÉ DE ACERO | carpincho musculoso de pie, con antifaz y capa | yaguareté robot plateado |
| 31 | EL HOMBRE MOSCA (edición zombie) | LOS MUERTOS VIVOS | el mismo Hombre Mosca, de noche, con cielo verdoso | una horda de zombies de piel verde saliendo de la niebla |

La lista completa de los 120 títulos está en el juego (`COMICS` en `index.html`) y en el cuadro "Tus cómics" de la Pausa a medida que se juntan.
Conviene hacer primero una sola tapa de muestra, verla en el juego y recién después seguir con el resto en el mismo estilo.
