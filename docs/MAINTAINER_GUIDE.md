# Maintainer guide: ReCoreUI Nexus

Maintainer: [jaf1887](https://github.com/jaf1887). Development branch: `9.0-nexus`.

## How to help

- Check [known issues](KNOWN_ISSUES.md) and the [roadmap](ROADMAP.md) before opening a report.
- Report a reproducible problem using the [bug template](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/issues/new?template=bug_report.md). Suggest a distinct improvement using the [feature template](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/issues/new?template=feature_request.md).
- Follow the [contribution guide](../CONTRIBUTING.md); reference upstream commits and licenses. Use the [security reporting procedure](../SECURITY.md) for vulnerabilities.
- Good first contributions are documentation corrections, synthetic regression fixtures, and reproducible source-check failures. Do not volunteer to flash experimental artifacts.

## Triage and review

1. Confirm the exact branch, commit and supported hardware/firmware context; distinguish a confirmed regression from a hypothesis.
2. Reproduce with the smallest safe, sanitised input. If not reproducible, ask for missing evidence rather than closing as fixed.
3. Label issues by area (documentation, source/build, compatibility, security or feature) and status (needs evidence, confirmed, blocked, resolved).
4. Review one focused change at a time. Require relevant checks, preservation of upstream attribution, and a rollback/compatibility assessment where applicable.
5. Link the fixing PR and the actual verification evidence when closing an issue. Update the [changelog](../CHANGELOG.md) and [release checklist](RELEASE_CHECKLIST.md).

## Evidence and project usage

Record actual issue resolutions, independent contributions and verified workflow links. Public GitHub insights and genuine tester feedback can document adoption over time. Do not invent downloads, stars, user counts, successful builds or community endorsements. A source-only CI badge is not a firmware safety claim.

Historical evidence: [workflow run 49320561824](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/actions/runs/49320561824) completed its source/documentation and synthetic fixture job successfully. See [test report](../TEST_REPORT.md). No physical Nexus boot or flashable release is established.

## Release policy

Maintain development progress transparently. Only publish a release after the appropriate gates are verified with dated, revision-specific evidence. Do not distribute proprietary inputs, private logs or signing material. See [upstream credits](UPSTREAM_CREDITS.md).

## Release-note format

- Version/tag and exact commit
- Supported model and firmware context
- Changes since the previous verified release
- Test results with workflow/report links; mark not run, failed and blocked gates
- Known issues, limitations and recovery guidance
- Published artifact checksums and required corresponding source (if applicable)

No release-note template is evidence of a release.
