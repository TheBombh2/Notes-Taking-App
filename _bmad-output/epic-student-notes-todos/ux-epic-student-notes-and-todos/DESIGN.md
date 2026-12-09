---
name: Study Ledger
description: Epic-level visual direction for a calm, paper-and-ink student notes and todos app.
status: final
updated: "2026-12-09"
sources:
  - ./EXPERIENCE.md
  - ./ux-epic-student-notes-and-todos.md
  - ../tickets/story-organize-items-with-tags-and-lists.md
colors:
  background: '#fbf8f0'
  surface: '#fffdf7'
  surface-muted: '#f4efe4'
  text-primary: '#282d29'
  text-secondary: '#625a4f'
  action: '#59452b'
  on-action: '#ffffff'
  accent-clay: '#a43b2c'
  border: '#d5ccbb'
  control-border: '#80715f'
  focus: '#826341'
  error: '#8b2f27'
typography:
  body:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif'
    fontSize: 1rem
    fontWeight: '400'
    lineHeight: '1.5'
  heading:
    fontFamily: 'Georgia, "Times New Roman", serif'
    fontWeight: '500'
    lineHeight: '1.2'
  label:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif'
    fontSize: 0.875rem
    fontWeight: '600'
rounded:
  sm: 0
  md: 0.125rem
spacing:
  unit: 0.5rem
  gutter: 1rem
  section: 1.5rem
  content-max: 54rem
components:
  quick-capture:
    background: '{colors.background}'
    borderBlock: '1px solid {colors.border}'
    padding: '{spacing.gutter}'
  capture-control:
    background: transparent
    border: '0'
    borderBottom: '1px solid {colors.control-border}'
    radius: '{rounded.sm}'
  primary-button:
    background: '{colors.action}'
    foreground: '{colors.on-action}'
    radius: '{rounded.md}'
  item-row:
    background: transparent
    borderTop: '1px solid {colors.border}'
    padding: '{spacing.gutter}'
  tag-chip:
    background: '{colors.surface-muted}'
    foreground: '{colors.text-primary}'
    border: '1px solid {colors.border}'
    radius: '{rounded.md}'
  type-label:
    color: '{colors.focus}'
---

## Brand & Style

Study Ledger should feel like a well-kept study notebook: warm paper, clear ink, and calm order. Use serif headings for a quiet editorial note, with practical sans-serif body text, labels, and controls. Keep the product useful before it feels decorative: quick capture leads, organization stays easy to scan, and the interface avoids productivity hype.

## Colors

- `background` is the warm paper canvas; `surface` distinguishes form controls and raised content without a bright-white glare.
- `text-primary` and `text-secondary` carry reading hierarchy. Keep essential copy in the primary ink color.
- `action` is the restrained dark-brown primary action color; `on-action` labels it clearly.
- `accent-clay` is a sparing secondary accent for emphasis, never the only signal for a state.
- `border` and `control-border` separate content and define usable controls. `focus` and `error` remain distinct, readable states.

## Typography

Use the Georgia serif stack for page and section headings only. System sans-serif carries item text, helper copy, labels, buttons, and form controls. Keep body text at a readable 1rem baseline and let it wrap naturally; avoid all-caps body text and decorative display sizes.

## Layout & Spacing

Keep the current readable content measure near `{spacing.content-max}` with `{spacing.gutter}` page gutters. Quick capture remains the first prominent surface on Today and Inbox. Separate item rows with quiet rules rather than nested cards. At narrow widths, stack navigation and item actions, preserve the route hierarchy, and prevent horizontal scrolling; the exact breakpoint may be tuned during implementation.

## Shapes

Use square edges or only `{rounded.md}` rounding. Prefer thin rules and open space over shadows, pill tags, or a stack of elevated cards. Tag chips may have a subtle rectangular outline but should remain secondary to item text.

## Components

| Component | Visual treatment |
|---|---|
| Quick capture | Open, paper-toned region with clear separation rules; visually primary on Today and Inbox (`{components.quick-capture}`) |
| Capture controls | Understated underline/bottom border; keep the suggested type label and selected value visible before Add (`{components.capture-control}`) |
| Primary action | Dark ink-brown fill with white text; reserve for the main form action (`{components.primary-button}`) |
| Item row | Unfilled row separated by a fine rule; body and type lead, dates and membership follow (`{components.item-row}`) |
| Tag chip | Small, rectangular, low-contrast surface with readable ink; never a pill or the only cue (`{components.tag-chip}`) |
| Type label | Quiet clay/ink accent, distinct from body content (`{components.type-label}`) |

Use this direction across Today, Inbox, Edit, Lists, and Notification settings. Behavioral rules remain in [EXPERIENCE.md](./EXPERIENCE.md); visual styling must not move tags or list membership into quick capture or change the one-Add type correction flow.

## Do's and Don'ts

| Do | Don't |
|---|---|
| Keep capture visually first and organization metadata secondary | Let filters, tags, or list controls compete with capture |
| Use serif headings and sans-serif reading/control text | Set long item content or controls in decorative serif type |
| Use warm paper, dark ink, quiet separators, and restrained clay emphasis | Treat the old blue stylesheet as the selected direction |
| Keep keyboard focus, errors, empty states, and selected states visibly legible | Rely on color alone or use low-contrast text for quietness |
| Preserve compact, responsive item scanning | Add shadows, gradients, pill-heavy UI, or dashboard-style decoration |
