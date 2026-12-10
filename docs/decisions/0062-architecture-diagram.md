# 0062: Architecture diagram as Mermaid

- Status: accepted
- Date: 2026-12-10

## Problem
The README needs an architecture diagram that shows in a few seconds the path of
a request (browser, Caddy, store, api, Redis, item-CF, LightGBM) and that
training runs locally while serving runs on the server. It must be easy to
update when the system changes.

## Options considered
1. Mermaid in the README: GitHub renders it; the diagram is text in git, so a
   change shows in the diff; no image files or tools. Limited control over
   layout and colours.
2. A drawn image (draw.io or Excalidraw, exported as PNG or SVG): nicer and fully
   controlled, but the source is separate from the image, each change means
   exporting again, and the diff shows nothing.
3. ASCII art: works everywhere, but hard to read with many boxes.

## Decision
Option 1, Mermaid.

## Why
Diagram as code, like the Grafana dashboard (decision 0055). The look is enough
for about ten boxes.

## Consequences
- The diagram is rendered on GitHub; local Markdown viewers may show the source.
- A nicer image for slides can be drawn once from the same diagram if needed.
