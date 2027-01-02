# Release acceptance tracking

**0.24.0** and **0.24.1** were published unsigned and without the consumer checks
below. They remain open. Test the current 0.24.1 files and use the
[0.24.0 checklist](ACCEPTANCE_0.24.0.md) for the steps. Identify each candidate by its
full commit and asset hashes. Automated qualification and manual
acceptance have separate completion criteria. Attach the exact source commit,
package SHA-256 and observations; a closed issue without evidence does not
qualify a platform or distribution policy.

The [current release status](RELEASE_STATUS.md#0231-desktop-engineering-preview)
identifies the published 0.23.1 source and publication run. The archived
[2026-09-30 release snapshot](RELEASE_STATUS.md#archived-source-and-package-snapshot--2026-09-30)
identifies the main/experimental drafts recorded at that date, when both were
unpublished. The older
[dev25 handoff](DEV25_ACCEPTANCE_HANDOFF.md) preserves six-gate results and
package digests for `a88cfe1cfe20254638b7bd97ec9128e843578282`; do not use those
digests for a newer draft. All four manual gate issues below were still open
when checked through GitHub on 2026-09-30. A fresh check on **2026-10-06** found
all four closed, with the acceptance lists still unchecked and no issue comments
or attached completion records. That state does not establish acceptance of
0.23.0 or any later package. The broader analog/digital target is recorded in
[process and tapeout acceptance](PUBLIC_RELEASE_TARGETS.md).

| Gate | Tracking | Required evidence |
|---|---|---|
| Clean Windows 10/11 | [#8](https://github.com/jonahsaunders/IC-Design-Studio/issues/8) | Install without Python/EDA tools, first simulation, real PDK example, save/reopen, cancellation/recovery, paths with spaces, portable archive, upgrades, 100/150/200% and mixed-monitor scaling, keyboard/screen-reader review, uninstall preserving projects. |
| Native Ubuntu 24.04 | [#9](https://github.com/jonahsaunders/IC-Design-Studio/issues/9) | Clean archive launch, simulation and PDK workflow, settings migration, display/scaling, keyboard/accessibility and required OS runtime libraries. |
| Windows signing policy | [#10](https://github.com/jonahsaunders/IC-Design-Studio/issues/10) | Maintainer chooses signing infrastructure or explicitly accepts an unsigned engineering preview; record the decision and actual consumer installation behavior. If signed, verify signatures before final checksums. |
| Physical LAN/VPN | [#31](https://github.com/jonahsaunders/IC-Design-Studio/issues/31) | Separate physical clients, TLS trust and rejection, invitations/revocation, concurrent edits, interruption/reconnect/restart and exactly-once recovery across intended firewalls/VPNs. |

Issues #8–#10 were reopened because their earlier closures contained unchecked
acceptance lists and no completion records. Historical dev12 issue #11 and old
release evidence remain historical; they do not qualify current packages.
Historical issue wording may name an older candidate. Keep checks open until a
record names the candidate actually tested; do not reuse an older draft's package
identity for a newer build with the same version.

Both consumer-platform checks include VGA without external network access:
all eight presets, actual sound, keyboard/Gamepad controls, hide/resume, invalid
RTL, reload, save/reopen and project switching. Use the
[native acceptance tool](NATIVE_DESKTOP_ACCEPTANCE.md) and attach its JSON,
screenshots and sanitized logs. Leave `Not run`, failed or blocked items open.

## Automated candidate gates

1. Run all seven current gates: desktop/package, external interoperability,
   pinned physical, digital, VGA, statistical campaigns and reference
   compatibility on the selected source commit. Inspect failures and retained
   evidence before promoting the candidate.
2. Windows installation and Windows/Linux archive execution must include passing
   frozen VGA reports with all eight presets and the same clean commit/version.
   The Windows record must also match the setup executable's name and SHA-256
   and retain all three installed DPI probe reports. Each platform requires the
   expected application, corresponding source and evidence assets.
   The statistical evidence must identify the same commit/run and complete the
   1,152-case numerical workload with crash recovery and resolved trial results.
3. Manually dispatch [Prepare desktop release](../.github/workflows/release-preview.yml) with the full commit. The workflow verifies and stages a draft. Record the run ID and consult the [candidate checklist](STUDIO_COMPLETE_RC.md).
4. Run the native checks against these files, record the Windows signature or unsigned-preview decision and document any remaining network limitations. Review the [promotion procedure](RELEASING.md#public-release-preparation).
