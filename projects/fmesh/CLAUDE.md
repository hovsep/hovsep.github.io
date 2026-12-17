# The FMesh product page

`projects/fmesh/index.html` is deliberately **not** in the personal-site style. It is a landing
page that sends visitors to the FMesh repo, so it looks like a tech product site: white
background, teal-to-blue brand gradient, soft shadows, dark code window.

- `<body class="product">`, styles in `css/product.css`. All its classes start with `p-`
  (`.p-hero`, `.p-section`, `.p-btn`, ...). Its colours are `--p-*` tokens defined on
  `body.product` in that file; do not use them elsewhere, and do not use the personal-site
  hard-shadow components on this page.
- The site header and footer stay as on every other page. There is no breadcrumb.
- Facts on the page (features, limits, ecosystem, examples count) come from the FMesh README
  and repos. Re-check them against `github.com/hovsep/fmesh` before changing copy; do not add
  claims the README does not make. Avoid hard-coding version numbers.
- The code sample is hand-highlighted with spans: `.c` comment, `.s` string, `.k` keyword,
  `.f` function, `.t` type. Keep lines under ~90 characters so they fit the desktop window.
- The `FMesh page` workflow (`.github/scripts/fmesh-page-check.py`) runs daily: the sample must
  build and print the shown output on the latest fmesh release (it prints `uppercase`'s `res`
  port), every Go name in inline `<code>` must exist in fmesh or fmesh-hub, and links must answer.
- Sections, top to bottom: hero (pitch + animated hello-world mesh), numbers strip (with the
  live coverage badges), how it works, quick start, features bento, examples gallery
  (`video/` with `image/*-poster.jpg`, recorded from fmesh-examples), honest fit, closing call
  to action. Examples are always shown running (looping muted video), never as a static image.
- Motion is CSS only: keyframes for the hero mesh, scroll-driven `animation-timeline: view()`
  for section reveals, guarded by `@supports` and `prefers-reduced-motion`. `html, body` use
  `overflow-x: clip` here, because `hidden` makes body a scroll container and breaks it.

## The mesh variant

`projects/fmesh/mesh/index.html` is the same page drawn as a mesh: every block is a component
(`.m-comp`, with in/out ports and a cycle chip), pipes (`.m-pipe`) connect them, and a signal
travels down as you scroll. Styles in `css/mesh-page.css` (`m-` classes, on top of
`product.css`, body `class="product mesh-page"`). Each pipe and component has its own named
view timeline narrowed to one line on screen (`--m-band`), so no JavaScript is needed. Without
scroll-driven animation support, or with reduced motion, it renders as a static diagram. On
phones the spine moves to the left edge and the fan-out becomes a bus down the left side.
Keep its copy in step with the main page.
