# Source identities and packaging decisions

## Refreshed source

`source_archive.json` identifies the downloaded project input by byte size, MD5 and SHA256. Its historical `Vol25` filename does not override the actual constants: GPIO14 capture/wake, audio enabled, startup volume30/30.

`uploaded_application_sha256.json` covers all13 application files plus `platformio.ini`. They are preserved exactly. Inherited GPIO0/BOOT/volume25 comments and UI strings are documented rather than silently treated as current settings. User confirmation kept volume30.

The input archive's old project-hash manifest no longer matched `Config.h` and `main.cpp`; the1,336-file SDK identity still matched. The repository does not revert the user's newer files to satisfy the obsolete manifest.

## Retained resources

`resource_sha256.json` identifies the included audio, dataset metadata/example, KiCad sources, training code/log, historical evaluation evidence, codebook and font notice. The files reflect either a direct preserved copy or an explicitly documented portable/documentation adaptation. It is a file-integrity record, not new physical validation.

- Audio MP3s and track/source hashes are preserved. The old audio-instructions paragraph describing automatic muted/capped output was replaced with current manual30/30 instructions.
- The dataset audit's workspace defaults were made repository-relative. Original trial-recovery/numeric logic was not changed. The full source data and generated68.9 MB import ZIP are linked/rebuildable, not bundled.
- Audio-processing script workspace paths/overwrite guards were adapted; effects were not rerun for packaging. Historical plans/evidence are retained in `audio/processing/`.
- Hardware schematic/project, expert-editor training source, original job log, complete metrics JSON, matrices and historical live source logs are preserved.
- Tests' old25/GPIO0 expectations and corresponding pass messages were updated to30/GPIO14. Runtime application files were not altered.

## Deliberate exclusions

The public tree omits:

- The full report and report-derived personal/enrolment/officials' material.
- `.pio` build products, editor state, embedded history, backups and locks.
- The obsolete precompiled volume25 image and its stale validation claims.
- The large raw source and regenerated sensor datasets.
- Original/unprocessed voice archive, temporary WAVs/ASR experiments and unrelated workspace files; processed final recordings are included.
- The subscription-marked Edge Impulse SDK and newly compiled firmware containing it.

`model_sdk_sha256.json` identifies the exact expected library without republishing its code. `model_licensing_summary.json` lists38 files carrying subscription notices; it is not a replacement licence. Authorised users can import their own exact source archive locally with all notices intact.

## Validation and publication state

Current software checks are in `docs/validation/`; their scope is explained by [docs/VALIDATION.md](../docs/VALIDATION.md). The compile used the exact locally imported export, after which the SDK/build directory was removed from the public payload. No hardware was flashed.

A local source tree/package is not a remote GitHub repository. `PUBLISHING.md` provides account-authenticated steps; no owner, remote URL, remote commit or hosted Actions result is invented here. The publication-state field in `source_archive.json` records the state **at preparation**, not an automatically updating remote status.
