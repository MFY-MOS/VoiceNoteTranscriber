# Acceptance review

Status is for the source snapshot. Done means the stated check ran here. Not done includes implemented features without sufficient evidence. Windows checks are tracked in GitHub Actions.

| Brief | Status | Evidence or missing proof |
|---|---|---|
| 0. Repeated test and repair | Not done | BUGS.md records regressions. Release issues remain |
| 1. Single and batch audio, drop, folder, choose, copy, display and save | Done on Linux | test_window, test_vad_translation, test_cli_lock |
| 1. Urdu, Punjabi and English within one sentence and recording lengths from one second to hours | Not done | FLEURS monolingual tests only. No owner recordings |
| 1. No video, cloud UI, subtitles, accounts, updates or downloader in app | Done by inspection | app/ui.py and app/core.py. fetch.py is build-only |
| 2. No network or cloud services after setup | Not done | Local paths, offline flags and CPU only in core. Firewall test passed on five files. huggingface_hub remains a transitive Python dependency |
| 2. Windows 10 and 11, four cores and 8 GB, no extra installs | Not done | Windows CI passed. Target desktop checks pending |
| 2. Preserve audio and avoid private logs | Not done | test_bad verifies exception privacy. Windows file hashes matched |
| 3. List, selection, states, Open, stop, confirm close and single instance | Not done | test_window and test_cli_lock cover most states. Shell Open untested |
| 3. Three saved options, RTL and About | Not done | QSettings and Qt editor implemented. Native visual check pending |
| 3. Timed progress, battery, awake and friendly errors | Not done | test_window and test_bad. Real ETA and power checks pending |
| 4. Name clashes, read-only fallback, already done, BOM | Done on Linux | test_vad_translation, test_fallback_collision. Permission failure simulated |
| 4. Headers, short paragraphs, long timestamps, English section | Not done | test_three_hour_recovery covers timestamps. Full translated file review pending |
| 4. Partial and final rename, safe disk failure | Done on Linux | test_resume, test_full_disk, test_stop_first_chunk |
| 4. Confirm replacement and notify save location | Not done | Native dialog checks pending |
| 5. Python 3.11, Qt, PyAV, CPU int8, physical core count, ONNX | Done on Linux | requirements.in, tests/test_formats.py, core.model and local model runs |
| 5. Exact model versions and hashes | Done | fetch.py returned 0 after checking all files in models.json |
| 5. Prequantized storage and equivalence | Not done | Runtime int8 used. See DECISIONS.md |
| 5. PyInstaller onedir and Inno Setup 6 | Done | Windows run 49907096921 |
| 6. Language threshold, blocked scripts, repeated phrases and confidence filters | Done on Linux | test_script and test_vad_translation |
| 6. Beam, temperature, model reuse, translation routing and VAD threshold | Done for routing | core.speech, cached core.model and test_vad_translation at 120 and 121 seconds |
| 6. Music and silence | Not done | test_quiet covers silence and a 440 Hz tone only |
| 6. Silence cuts, no lost samples, recovery after process kill | Done for sample order | test_join and test_three_hour_recovery. Real Fast integration passed on the sparse fixture. No word-level guarantee |
| 6. Real long audio, exact joins, CPU priority, memory, resume UI, ETA and sleep | Not done | See REPORT.md and TESTING.md |
| 7. Named setup archive with parts, shortcuts, icon, version, size, stable AppId, uninstall | Not done | Setup and uninstall tested. Native shortcuts and size need visual review |
| 7. Hidden CLI | Done for successful cases | Five installed CLI runs passed |
| 8. Complete build, packaging workflow and SHA256 upload | Done | Run 49907096921 |
| 9A. Public clips and generated format fixtures | Done on Linux for listed codecs | tests/data, test_format, test_amr and test_bad. No owner samples |
| 9B. Tests for every requested UI and recognition behavior | Not done | See test inventory and timing limitations |
| 9C–F. Accuracy, resource use, ETA, format robustness and performance | Not done | REPORT.md lists measurements and gaps |
| 9G. Offline installation, five files, update and removal | Done on runner | tests/package.ps1 passed with outbound block for CLI |
| 9H. Manual checklist | Done | TESTING.md |
| 10. Destructive cases, repeated quality review, no open high or medium defects | Not done | See BUGS.md. Lint passed. Real lock, rename, sleep and low-memory cases pending |
| 11. All acceptance criteria | Not done | Artifact available. Clean Windows desktop tests pending |
| 12. Source, documentation and status | Done for development | README.md, DECISIONS.md, TESTING.md, BUGS.md, REPORT.md and draft third-party inventory |
| 12. Finished offline installer and verified checksum | Done for CI | See REPORT.md and SHA256SUMS.txt |
