# Design system

The site uses the existing static HTML, shared `style.css`, and the focused
`design.css` layer. Preserve source typography and reading order, visible focus
styles, responsive layouts, semantic headings, and reduced-motion behavior.

The dependency-free Chromium browser suite checks light/dark presentation,
320–1920 px viewport widths, 200% text sizing, keyboard navigation, reader
controls, and content visibility. Run `node tests/frontend_browser.mjs` after
frontend changes.
