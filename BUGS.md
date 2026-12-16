# Regression log

| Symptom | Cause | Change | Evidence |
|---|---|---|---|
| CLI and GUI failed at startup | PySide6 requires a timeout in tryLock | Pass zero milliseconds | test_cli_lock failed with TypeError before the change and passed afterwards |
| Stop during initial long chunk left no partial file | Initial write happened after the first chunk | Write a partial header before decoding | test_stop_first_chunk failed then passed |
| UI timer missed 200 ms during stress | Repeated table work and CPU contention on a quota-limited host | Replaced cell widgets with text links and reduced updates per tick | test_window has both passes and failures. Keep open pending reliable Windows results |
| PyAV 14.4.0 installation attempted a source build | No suitable wheel on test host | Use 14.2.0 | Linux wheel installed. Format tests passed |

## Open release risks

Windows packaging, blocked-network CLI, reinstall and removal passed in run 49907096921. Clean disconnected desktop checks remain.

Medium — real mixed speech, non-tonal music, deep sleep, locked files and sustained memory need more testing. Hard cuts can lose words. Automatic filtering can remove valid repeated words. An interrupted re-transcription can require another confirmation. Owner recordings were not supplied.
Read-only folders with identically named files shared a destination. test_fallback_collision reproduced it. A stable source folder hash now prefixes fallback names.
Resume ETA counted previously saved audio as newly processed. test_resume_eta failed before the fix. A resume notification now lets the worker exclude completed audio from its speed calculation.

High — a benchmark switching from Accurate to Fast in one process exceeded 3.5 GB RSS with both models retained. The three-hour Fast-only run stayed below the limit. Consider unloading inactive weights or translating in a second pass. Both need additional timing and resume tests.

Windows run 49895902677 passed 36 tests but Inno failed in ISPPBuiltins. Replaced the Ver preprocessor definition with VoiceNoteVersion. Windows CTranslate2 also failed to import pkg_resources with setuptools 84. Pinned setuptools 80.9.0. Added compiler contract and speech import checks.

The original packaging test waited indefinitely for the entire child process tree and provided no per-command diagnostics. test_packaging_timeout first failed, then passed after limiting each process wait, reporting CPU and memory and capturing installer errors. Run packaging before benchmarks for faster diagnosis.

Run 49905392756 captured an unhandled PyInstaller startup dialog from the pkg_resources runtime hook. Vendored jaraco.context required backports.tarfile. Pin the external wheel and explicitly collect the module. test_frozen_pkg_resources checks both. The installed CLI test remains the runtime gate.

Windows venv launcher memory was about 4 MB despite a working model consuming hundreds of MB. The previous release check measured only the launcher. test_launcher_memory first failed, then passed after including all child processes. Kill the children too and require a plausible lower bound for the real speech memory measurement.
