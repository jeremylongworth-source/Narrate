# PMGate Narrate: Evidence Narrative identity

Version 1.0. Approved concept A and tagline, December 1, 2026.

**Turn evidence into understanding.**

## Palette

| Role | Colour |
|---|---|
| Accent | `#9F1239` |
| Accent hover | `#881337` |
| Evidence markers / selected accent | `#FECDD3` |
| Accent wash | `#FFF1F2` |
| Shared PMGate masthead | `#12283B` |
| On accent | `#FFFFFF` |

The folded page and three source markers represent source-attributed findings. Use the symbol for application icons; use the horizontal or stacked lockups where the full product name is needed. Lockup suffixes indicate the intended background; monochrome mark suffixes indicate the foreground colour. Preserve clear space and aspect ratio. Do not use the pale rose as small text on white.

## Inventory and use

- `marks/`: editable SVG masters and PNG equivalents.
- `lockups/`: transparent horizontal and stacked artwork for light and dark backgrounds, SVG and PNG.
- `icons/`: transparent PNG icon sizes, 16 to 256 pixels.
- `promotion/`: README banner (1280 x 320) and social preview (1280 x 640), SVG and PNG.
- `desktop/Assets/narrate-64.png`: desktop masthead asset.
- `desktop/Assets/narrate.ico`: Windows icon with 16, 24, 32, 48, 64, 128 and 256 pixel images.
- `asset-provenance.json`: artwork provenance and file digests.
- `SHA256SUMS`: checksums for all other package members, paths relative to repository root.

SVG wordmarks use outlined Inter glyphs, so rendering does not depend on installed fonts. No font files are included. Inter is distributed under the SIL Open Font License; see https://github.com/rsms/inter for source and license information. Outlined artwork is not a font distribution. No external illustration or third-party logo was incorporated. Final rights and redistribution approval remain with the repository owner.

This package changes no application logic, report definitions, HTML templates, verification semantics or historical identifiers. The desktop and report integration are separate work packages. Generated report visual changes require a compatibility plan and acceptance tests before implementation.
