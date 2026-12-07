---
name: Mindmap graph view
overview: Restyle both validation graphs into a left-to-right mind map. The root and its first children show first. Clicking a pill animates its children open, so the labels stay readable.
todos:
  - id: mindmap-layout
    content: Change GraphBoard to a left-to-right mind map that starts one level open and expands on pill click, with a short fitView animation.
    status: completed
  - id: pill-style
    content: Restyle orbit nodes as readable pills with a chevron and status color, and fade new nodes in.
    status: completed
isProject: false
---

# Mindmap graph view

Both boards already share [web/src/GraphBoard.jsx](web/src/GraphBoard.jsx). Today `treeLayout` runs dagre top-to-bottom, draws every node at once, and puts the label inside a 64–128px circle. Expand is a separate `+` button. That is why a real policy graph is hard to read.

The NotebookLM screenshots are a horizontal mind map: a pill on the left, curved links, children stacked to the right, and a click that fans the next level open.

## Layout and open behavior

In `treeLayout`:

- Switch dagre to `rankdir: "LR"` with wider rank spacing so each depth sits in its own column.
- Size each node from its label (`about 7.5px per character`, clamped), height about 40px, instead of the fixed circle sizes.
- Put handles on the right (source) and left (target). Use React Flow’s bezier edge, not `smoothstep` arrows.
- Start collapsed. Every node that has children is collapsed except roots (nodes with no parent). The first paint is the root plus its immediate children, which matches the first screenshot. Clicking a child reveals the next column.

Clicking the pill both selects it (the detail panel and the other board stay as they are) and toggles its children. The tiny `+` / `−` button goes away. A chevron on the pill shows that it can open.

After a toggle, ease `fitView` onto the opened node and its new children (`duration` around 450ms). Add a CSS transform transition on `.react-flow__node` so existing pills slide instead of jumping. New pills fade in.

## Look

In [web/src/index.css](web/src/index.css), change `.orbit` from a circle to a rounded pill: full label on one line, no radial gradient, no spinning hub ring. Keep the existing status colors (`covered`, `partial`, `violation`, `missing`, and the rest) as the pill border and a light fill, so the score is still visible. Selected pill keeps the primary outline.

User Graph and Ideal Graph both pick this up, because both render `GraphBoard`. Path A / Jev and the detail panel stay.