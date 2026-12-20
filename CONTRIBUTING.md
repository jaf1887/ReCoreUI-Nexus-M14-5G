# Contributing to ReCoreUI Nexus

Work from [the Nexus branch](https://github.com/jaf1887/ReCoreUI-Nexus-M14-5G/tree/9.0-nexus). To keep the checkout small, use the sparse clone in the [README](README.md). Use a separate personal branch for each change.

## Before opening a pull request

1. Explain the failure or question, affected model and build, and expected result. Identify the source of each observation.
2. Add a minimal regression case. Use synthetic images and fabricated device data in public fixtures.
3. Run `bash build.sh --check-port9`, `bash -n build.sh` and `git diff --check`. Report anything you could not run.
4. Include the files changed, storage or performance impact, rollback steps and remaining uncertainty. Label host, emulator and phone results separately.

For documentation changes, check both banner themes and follow all changed links. Use the names and colours in the [brand guide](docs/BRANDING.md). For firmware changes, read the [architecture](docs/ARCHITECTURE.md) and [security boundaries](SECURITY.md) first.

## What to keep private

Never upload firmware archives, partition dumps, proprietary apps, signing keys or raw logs. Remove account details, device identifiers, phone numbers, paths containing personal names and location information from evidence. Report security concerns privately using the [security guidance](SECURITY.md).

A passing source check does not establish bootability. Changes to the boot chain, encryption, policy, thermal controls or installer need separate technical review and physical evidence before release. Preserve existing attribution and identify the licence of any new dependency.

## Issue triage and release evidence

Use the repository's bug/feature forms and pull request template. Follow the [maintainer guide](docs/MAINTAINER_GUIDE.md) for review and the [release checklist](docs/RELEASE_CHECKLIST.md) for candidate-specific gates. Never claim unrun physical tests or report unverified adoption.
