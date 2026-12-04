---
name: Student notes and todos
description: Provisional reference for the current epic UI; values are observed in the shipped stylesheet, not a user-approved visual direction.
status: final
updated: "2026-12-04"
sources:
  - ../../../organizer/static/organizer/app.css
colors:
  background: '#f4f6f8'
  text-primary: '#17212b'
  navigation: '#16324f'
  on-navigation: '#ffffff'
  action: '#1769aa'
  on-action: '#ffffff'
  surface: '#ffffff'
  border: '#d5dde5'
  control-border: '#8797a8'
  text-secondary: '#526273'
  item-type: '#24577d'
  error: '#a32121'
  status-success: '#e4f4e9'
typography:
  body:
    fontFamily: system-ui, sans-serif
    fontSize: 1rem
    fontWeight: '400'
  heading:
    fontFamily: system-ui, sans-serif
    fontWeight: '700'
rounded:
  sm: 0.3rem
  md: 0.6rem
spacing:
  base: 1rem
components:
  quick-capture:
    background: '{colors.surface}'
    border: '1px solid {colors.border}'
    radius: '{rounded.md}'
    padding: '{spacing.base}'
  primary-button:
    background: '{colors.action}'
    foreground: '{colors.on-action}'
    radius: '{rounded.sm}'
    padding: '0.55rem 0.85rem'
  item-row:
    background: '{colors.surface}'
    border: '1px solid {colors.border}'
    radius: '{rounded.md}'
    padding: '{spacing.base}'
  type-label:
    color: '{colors.item-type}'
  form-control:
    border: '1px solid {colors.control-border}'
    radius: '{rounded.sm}'
---

## Brand & Style

This is an observed baseline extracted from the current [app stylesheet](../../../organizer/static/organizer/app.css), not a newly selected brand system. The first design exploration remains lo-fi; replace or confirm these values after the user chooses a visual direction.

## Colors

- `background` and `surface` distinguish the page canvas from content blocks.
- `navigation` and `action` are the current dark-blue header and primary button colors; their text uses white.
- `text-primary`, `text-secondary`, `item-type`, `border`, `control-border`, `error`, and `status-success` are observed text, label, and state colors.

## Typography

The current UI uses the platform `system-ui` stack. Preserve readable browser-native sizing unless a later visual direction deliberately changes it.

## Layout & Spacing

The current layout centers a 54rem content column and uses 1rem page padding, with a single-column mobile layout below 600px. This is an observed implementation baseline, not an approved layout constraint.

## Shapes

The current CSS uses 0.3rem control/button corners and 0.6rem content-block corners.

## Components

| Component | Current visual treatment |
|---|---|
| Quick capture | White card, border, medium radius, 1rem padding (`{components.quick-capture}`) |
| Primary button | Blue fill, white text, small radius (`{components.primary-button}`) |
| Item row | White surface, border, medium radius, 1rem padding (`{components.item-row}`) |
| Type label | Blue text (`{components.type-label}`) |
| Form control | Full-width field with gray-blue border and small radius (`{components.form-control}`) |

This describes the current implementation only; component styling and hierarchy should be revisited after the user picks a visual direction.

## Do's and Don'ts

| Do | Don't |
|---|---|
| Keep the current tokens provisional until a visual direction is chosen | Treat observed CSS as confirmed brand identity |
| Preserve clear distinctions between primary actions, secondary actions, and destructive actions | Let Delete compete with capture or task completion |
