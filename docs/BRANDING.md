# ReCoreUI Nexus identity

**Engineered Beyond Stock.**

Use **ReCoreUI Nexus** for the project, **ReCoreUI Nexus 9.0 Core** for the first stable release target and **ReCoreUI Nexus 9.0 Ultra** for the deferred feature profile. Keep the development label visible until release criteria are met.

| Asset | Use |
| --- | --- |
| [Transparent N](../assets/brand/nexus.svg) · [Light tile](../assets/brand/nexus-light.svg) · [Dark tile](../assets/brand/nexus-dark.svg) | The two vertical rails stand for hardware and software. The folded diagonal connects them. Preserve the aspect ratio. |
| [Light banner](../assets/brand/banner-light.png) · [Dark banner](../assets/brand/banner-dark.png) | Responsive README header. Static artwork keeps the title readable without motion. |
| [Social preview](../assets/brand/social-preview.png) | 1280 × 640 image for link sharing |
| [Documentation header](../assets/brand/documentation-header.png) | 1280 × 144 image for engineering notes |

Midnight Black `#0B1120` and White `#FFFFFF` provide the backgrounds. Electric Blue `#38BDF8` and Nexus Purple `#8B5CF6` identify the connecting strokes. The light banner uses darker text for contrast.

## Scope of the change

- The [build manifest](../BUILD_MANIFEST.json) defines display names and planned filenames. The package convention is `ReCoreUI-Nexus-9.0-<profile>-SM-M146B-<revision>.zip`. This is a naming rule only.
- The legacy installer template has revised display text. Its commands, model and version placeholders remain unchanged. No installer has been run on a phone.
- About Phone and build display properties require review against the real M17 framework. The inherited 8.5 build variables, Samsung identifiers, CSC keys and package names remain unchanged.
- The SVG and PNG artwork is for documentation. Boot logos, animations, QMG assets and partition images require separate format, size, recovery and physical boot validation.

The `9.0-m17-ultra` branch also carries the private Core experiment. Its name predates the decision to defer Ultra. The tag `backup/pre-nexus-20261214` captures the source immediately before the rebrand, including the locally completed Core pipeline. The previous ROM upload workflows remain available in history. Nexus CI runs host checks only.
