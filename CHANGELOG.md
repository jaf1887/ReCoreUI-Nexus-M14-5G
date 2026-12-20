# ReCoreUI Nexus changelog

## Unreleased · Nexus identity

- Added pinned M17 catalogue archive checks and a verified offline Core logical-input staging command with role separation, aligned capacity and digest checks. Staging is not a complete ROM or flashable output.

- Added Revamp 8.5 resource-decoding/tool diagnostics, isolated blur-slider source references and read-only USB/SSRM/blur compatibility triage. No firmware fixes are claimed until verified on Nexus Core. See the [integration review](docs/roadmap/REVAMP_8_5_INTEGRATION.md).

- Added public issue and pull request templates, maintainer triage guidance and a candidate-specific release evidence checklist. Documentation only; no new firmware or kernel build is claimed.

- Adopted ReCoreUI Nexus and the `9.0-nexus` development branch. Preserved the former branch and tagged the pre-rebrand source.
- Added an original N mark, theme-aware banners, documentation header and social artwork.
- Separated host checks from historical firmware upload workflows. Updated display names and installer copy. Boot assets and firmware identifiers are unchanged.
- Added a portfolio overview, technical architecture, roadmap, contribution guidance and a record of upstream contributions.

## Pre-Nexus engineering work

- Forked Abhinav-Sharmaaaa/ReCoreUI-Revamp at `9541962eb12a511d368c917c6a3fa426711a4f45` and preserved the [MIT licence](LICENSE).
- Added INS firmware records, role separation, resumable archive intake, partition reconstruction and thermal, kernel, AVB and native dependency checks.
- Kept the inherited 8.5 build path disabled. No firmware release accompanied these source changes.
