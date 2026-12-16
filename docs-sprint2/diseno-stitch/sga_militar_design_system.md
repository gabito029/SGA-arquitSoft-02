---
name: "SGA Militar — Sistema de Gestión de Almacén"
description: "Sistema de diseño táctico-operativo en gama verde militar y pergamino cálido para la gestión de almacenes, solicitudes y control de stock."
---

## Overview

SGA Militar es un sistema de diseño operativo diseñado para entornos de logística militar e intendencia (almaceneros, jefes de almacén, oficiales de logística y comando). Transmite disciplina, claridad operativa y legibilidad inmediata bajo presión.

El estilo combina **Moderno / Corporativo Táctico** con **Capas Tonales**: fondos en pergamino cálido que reducen la fatiga visual en jornadas largas, encabezados en verde oliva militar profundo con acentos en latón/bronce institucional, y tarjetas blancas limpias con bordes sutiles y tipografía tabular monoespaciada para códigos, vales y cantidades.

## Colors

La paleta parte del **Verde Oliva Militar (`#434E29`)** como color institucional de comando y navegación, equilibrado con superficies en **Pergamino Cálido (`#FCF9F3`)** y acentos funcionales en **Latón Táctico (`#8B7325`)**, **Verde Operativo** (aprobado/óptimo), **Ámbar Alerta** (en trámite/umbral) y **Rojo Crítico** (stock bajo/rechazo).

- **Primary / Primary Container:** Verde oliva profundo para barra superior, acciones principales y estados activos.
- **Secondary:** Oliva neutro para filtros, etiquetas secundarias y jerarquía de apoyo.
- **Surface & Containers:** Escala tonal de pergamino cálido (`#FCF9F3` → `#FFFFFF` → `#F0EEE8`) para separar bloques sin sobrecargar de bordes.
- **Semantic Status:** Uso estricto para estados de stock (crítico, en umbral, óptimo) y flujos de aprobación (`REQ`). Nunca decorativo.

```yaml
colors:
  brass-accent: "#8B7325"
  on-brass-accent: "#FFFFFF"
  success: "#2E6B3E"
  on-success: "#FFFFFF"
  success-container: "#E3F2E6"
  on-success-container: "#1B4326"
  warning: "#946200"
  on-warning: "#FFFFFF"
  warning-container: "#FBF1D9"
  on-warning-container: "#5C3D00"
  light:
    primary: "#2D3714"
    on-primary: "#FFFFFF"
    primary-container: "#434E29"
    on-primary-container: "#E9F7C4"
    secondary: "#5C604E"
    on-secondary: "#FFFFFF"
    secondary-container: "#E1E5CD"
    on-secondary-container: "#2E3222"
    tertiary: "#452A44"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#5D405B"
    on-tertiary-container: "#FFD6F8"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
    background: "#FCF9F3"
    on-background: "#1B1C18"
    surface: "#FCF9F3"
    surface-dim: "#DCDAD4"
    surface-bright: "#FCF9F3"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F6F3ED"
    surface-container: "#F0EEE8"
    surface-container-high: "#EAE8E2"
    surface-container-highest: "#E4E2DD"
    on-surface: "#1B1C18"
    surface-variant: "#E3E3D6"
    on-surface-variant: "#46483E"
    outline: "#76786D"
    outline-variant: "#C6C7BA"
    inverse-surface: "#30312D"
    inverse-on-surface: "#F3F1EB"
    inverse-primary: "#BFCC9C"
  dark:
    primary: "#BFCC9C"
    on-primary: "#2A3412"
    primary-container: "#434E29"
    on-primary-container: "#E9F7C4"
    secondary: "#C4C9B2"
    on-secondary: "#2E3222"
    secondary-container: "#444937"
    on-secondary-container: "#E1E5CD"
    tertiary: "#E1BBDC"
    on-tertiary: "#422741"
    tertiary-container: "#5D405B"
    on-tertiary-container: "#FFD6F8"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    background: "#131410"
    on-background: "#E4E2DD"
    surface: "#131410"
    surface-dim: "#131410"
    surface-bright: "#393936"
    surface-container-lowest: "#0E0E0B"
    surface-container-low: "#1B1C18"
    surface-container: "#1F201C"
    surface-container-high: "#2A2A27"
    surface-container-highest: "#353531"
    on-surface: "#E4E2DD"
    surface-variant: "#46483E"
    on-surface-variant: "#C6C7BA"
    outline: "#909286"
    outline-variant: "#46483E"
    inverse-surface: "#E4E2DD"
    inverse-on-surface: "#30312D"
    inverse-primary: "#57633C"
```

## Typography

La jerarquía tipográfica combina **Red Hat Display** para titulares y métricas de impacto, **Commissioner** para lectura funcional y controles, y **Red Hat Mono** para códigos de ítem (`INT-010`), números de requerimiento (`REQ-2026-000002`), montos y cifras de inventario con alineación tabular.

```yaml
typography:
  display-lg:
    fontFamily: "Red Hat Display"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 42px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Red Hat Display"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "Red Hat Display"
    fontSize: 24px
    fontWeight: 700
    lineHeight: 30px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Red Hat Display"
    fontSize: 20px
    fontWeight: 700
    lineHeight: 26px
    letterSpacing: 0px
  title-lg:
    fontFamily: "Red Hat Display"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  title-md:
    fontFamily: "Commissioner"
    fontSize: 15px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Commissioner"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  body-md:
    fontFamily: "Commissioner"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Commissioner"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0.1px
  label-lg:
    fontFamily: "Commissioner"
    fontSize: 13px
    fontWeight: 600
    lineHeight: 18px
    letterSpacing: 0.3px
  label-sm:
    fontFamily: "Commissioner"
    fontSize: 11px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.6px
  mono-md:
    fontFamily: "Red Hat Mono"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
```

## Layout & Spacing

El sistema emplea un **Grid Fluido de 12 columnas** en escritorio (contenedor máximo `1360px` con márgenes de `24px`) que colapsa a 2 columnas en tablet (`md:`) y 1 columna en móvil. Utiliza una escala estricta de **8px** (con paso medio de `4px` para microajustes internos en tablas y badges).

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 32px
  page-margin: 24px
```

## Elevation & Depth

Se prioriza la **profundidad tonal con bordes sutiles** sobre sombras pesadas. Las tarjetas reposan sobre `surface-container-lowest` (`#FFFFFF`) sobre un lienzo `surface` (`#FCF9F3`) delimitadas por un borde fino de `1px` en `outline-variant` (`#C6C7BA`). La barra superior institucional en `primary-container` (`#434E29`) lleva un filete inferior de `2px` en `brass-accent` (`#8B7325`) para anclar la autoridad visual.

## Shapes

Geometría **táctica y funcional**: esquinas moderadamente redondeadas (`6px`–`8px`) que evitan tanto la dureza brutalista como el exceso lúdico. Las píldoras de estado usan redondeo completo (`9999px`).

```yaml
rounded:
  sm: 4px
  DEFAULT: 6px
  md: 8px
  lg: 12px
  xl: 16px
  full: 9999px
```

## Motion & Micro-interaction

Transiciones rápidas, secas y predecibles. Ningún elemento rebota ni anima propiedades de layout; solo cambian opacidad, color y transformación ligera. Se respeta `prefers-reduced-motion`.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 140ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Tono de voz:** Directo, institucional y operativo. Evita adornos comerciales o frases vagas.
- **Mayúsculas:** Tipo oración en descripciones y mensajes; mayúsculas sostenidas solo en códigos (`REQ-2026-000002`, `INT-010`, `BIM-11`) y encabezados de tabla breves.
- **Etiquetas de acción:** Verbos claros orientados al resultado (`Despachar vale`, `Registrar ingreso`, `Aprobar solicitud`, `Verificar PDF`).
- **Cifras y fechas:** Formato `DD/MM/YYYY`, moneda `S/ 0,00` y números con `tabular-nums` para lectura rápida en columnas.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
