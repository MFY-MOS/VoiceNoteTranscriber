# Windows build report

[Windows run 49907096921](https://github.com/MFY-MOS/VoiceNoteTranscriber/actions/runs/49907096921) passed at source commit 2c0b40b. [Download the installer package](https://github.com/MFY-MOS/VoiceNoteTranscriber/actions/runs/49907096921/artifacts/17053000027) and verify [SHA256SUMS.txt](SHA256SUMS.txt). The inner ZIP is 4,863,145,469 bytes. The workflow tested archive integrity and ran 41 passing pytest tests, with one warning. Ruff passed.

The installed CLI processed five clips under an outbound firewall block. In-place reinstall preserved a settings file. Silent uninstall removed the checked folders and uninstall key. Audio and transcript hashes matched. The firewall covered transcription after installation. A clean offline Windows 10 and 11 desktop installation and GUI startup timing still need manual checks.

| Mode | Urdu errors on 487 characters | Seconds per audio minute |
|---|---:|---:|
| Fast | 37 (7.60%) | 210 |
| Accurate | 38 (7.80%) | 296 |
| Accurate with translation | 38 (7.80%) | 349 |

[Per-clip measurements](evidence/windows.jsonl) use three Google FLEURS clips per language. The first two speed rows cover nine clips each, including model startup. Translation used the three Urdu clips with the model already loaded. The error rate scores Urdu output only. English translations were present but their meaning was not graded. Both models returned Latin letters for English and Urdu script for Urdu and Punjabi. No private or mixed-language recordings were available.

The three-hour Fast fixture contained two short clips separated by silence. The process tree was killed after a checkpoint. Resuming took 40.22 seconds and an uninterrupted pass took 63.64 seconds. Transcript bodies matched. Peak sampled process tree RSS was 2,055,389,184 bytes. This does not establish memory use or ETA for continuous speech or two loaded models. See [owner checks](TESTING.md).

# Development test report

Initial Linux development report. Check GitHub Actions for later Windows results. The source package contains no setup executable, models or installer checksum. The .zip.sha256 alongside it identifies the source archive only.

## Linux checks

| Check | Result |
|---|---|
| Python 3.11 and Qt offscreen | 41 passed in 19.96 s on the updated suite. Earlier run had 36 passes in 28.32 s. Maximum sampled UI gap 113 ms. See evidence/linux-final.txt |
| Model acquisition | Both releases passed SHA256 verification via fetch.py |
| CLI | Fast produced a readable English transcript for en_us-0.wav |
| Core | Language boundary, filters, disk full, resume, read-only fallback, replacement, input rename, no source changes, lock and VAD routing tested |
| Window | Folder of 200 WAVs, duplicate drop, file dialog, progress, close rejection and clipboard tested. Some loaded runs exceeded the 200 ms threshold |
| Formats | 18 format and error tests. Resampling and decoding checked independently of speech accuracy |
| Quality | Ruff passed on application, build helpers and tests |
| Windows installation, update and removal | Not run |

## Urdu character error rate

| Model | FLEURS test clips | Edits / reference characters | CER |
|---|---:|---:|---:|
| Fast | 3 | 36/487 | 7.39% |
| Accurate | 3 | 38/487 | 7.80% |

Levenshtein distance over extracted FLEURS normalized references versus recognized text. Only surrounding whitespace was stripped. Spaces and punctuation count. This small sample cannot establish general accuracy. No private samples were supplied. See evidence/fast.jsonl and evidence/accuracy.jsonl. One Accurate Urdu clip also returned 17 translation tokens separated by whitespace. No bilingual reviewer has graded that translation. No paired prequantized comparison was run.

## Observed processing time

| Setting | Audio seconds | Elapsed seconds | Seconds per audio minute |
|---|---:|---:|---:|
| Fast | 30.60 | 413.9 | 811.7 |
| Accurate | 24.36 | 339.0 | 835.0 |
| Accurate plus translation | 6.24 | 269.1 | 2587.1 |

Elapsed observations only. The cloud CPU quota was two cores. Fast measurements include cold loading, concurrent work and deliberate process pauses during UI isolation. The Accurate subset ran with OMP_THREAD_LIMIT=1 alongside another job. Clips differ. These timings cannot rank modes or predict Windows speed. Native start time, installer size and ETA error remain unmeasured.

## Recovery and limits

The synthetic three-hour file has real FLEURS speech near the start and end and silence elsewhere. The test checks that the completed transcript body after a process kill matches an uninterrupted run and checks memory by sampling child RSS. See evidence/long-run.txt for observed results. The kill and resume test passed with 1,847,357,440 bytes peak sampled RSS. The uninterrupted run took 213.07 seconds. Both bodies matched. Separate switching between both models in one process exceeded 3.5 GB RSS, so this memory result applies to Fast alone. Continuous conversation remains untested. Real music, accents, mixed speech, low-memory operation, network isolation and native controls need further review. See ACCEPTANCE.md and TESTING.md.

One Punjabi clip produced Urdu-script characters with neither excluded Indic range. Its reference uses Gurmukhi. Cross-script raw edit counts in the diagnostic JSON are unsuitable for Punjabi accuracy. The child RSS observation after switching models was 4,235,489,280 bytes. For now use a single speed per session and restart before switching. For lower memory with translation use Accurate from a fresh start. Future options include a separate translation pass or unloading an unused model when changing speed. Both trade additional load time against memory.
