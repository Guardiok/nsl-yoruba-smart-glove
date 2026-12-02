# Technical tools

Run core checks from the repository root. They use Python's standard library; host tests additionally need a C++17 compiler.

| Command | What it does |
|---|---|
| `python tools/verify_project.py` | Verify uploaded application and retained resource hashes; SDK optional |
| `python tools/verify_project.py --require-sdk` | Also require every expected locally imported model file |
| `python tools/check_repository.py` | Check GPIO14/volume30, codebook/audio hashes, trial metadata and retained metric consistency |
| `python tools/run_native_tests.py --sanitizers` | Compile/run12 logic +10 actual-application mock groups with ASan/UBSan |
| `python tools/summarize_results.py` | Recalculate all four retained offline matrices and group summaries |
| `python tools/check_audio_card.py audio` | Read-only check for35 nonempty correctly named MP3s |
| `python tools/check_audio_card.py audio --probe` | Add optional external `ffprobe` checks |
| `python tools/import_model_sdk.py --help` | Exact, hash-checked local model import; see `model/README.md` |

- [Dataset tools](../data/README.md): reconstruct the36-class sensor import ZIP from the pinned public source, without modifying retained inertial values or uploading anything.
- [Audio tools](audio/README.md): optional historical splitting/effect/encoding workflow in a new isolated workspace; the final MP3s are already supplied.
- [Historical live analysis](../evaluation/README.md): `evaluation/live/reproduce_analysis.py`, run in a scratch copy if you do not want to rewrite tracked analysis files.
- [Expert training](../training/README.md): Studio-dependent code, **not** a standalone script or part of host tests.

These tools do not flash hardware, create new gesture/audio/power measurements, publish a repository or grant model/asset rights.
