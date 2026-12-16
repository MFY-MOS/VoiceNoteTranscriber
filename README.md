# Voice Note Transcriber

Windows 10 and 11 x64. [Download Windows-Setup](https://github.com/MFY-MOS/VoiceNoteTranscriber/actions/runs/49907096921/artifacts/17053000027) (4.86 GB). Sign into GitHub to download the artifact. It expires on March 16, 2027. The installed app needs no account. [Checksums](SHA256SUMS.txt) · [Windows report](REPORT.md). See ACCEPTANCE.md before relying on it.

## Install a verified build

- Download the Windows-Setup artifact from a successful GitHub Actions run. Extract the outer archive.
- Compare the SHA256 of the Setup ZIP with the matching .sha256 file using Get-FileHash in PowerShell.
- Extract the Setup ZIP. Keep the .exe and every .bin together. Run Setup from that folder.
- The installer is unsigned. Only if you trust the source and checked the hash, select **More info** then **Run anyway** in SmartScreen.
- Setup installs for your Windows user. It includes both speech models. You need no separate Python, FFmpeg, GPU or sign-in.
- Keep several GB free. Close the app before installing an update. To remove it, use Windows Settings → Apps → Installed apps → Voice Note Transcriber → Uninstall. Save your transcripts separately before removing unfinished jobs.

## Use

1. Drop audio files or a folder into the window. You can also use **Choose files**.
2. Leave **Accurate** selected for large-v3. Choose **Fast** for large-v3-turbo.
3. Use **Auto** for Urdu, Punjabi and English. Use **English only** for English recordings.
4. Enable **Also make English translation** for a second pass with large-v3. It can take twice as long or longer.
5. Click **Transcribe**. Select a row to read or copy the text. **Open** opens the saved file. **Open folder** shows its folder.
6. Use **Stop** and wait for the current window to finish. Continue with the same options. Restarting may repeat computation since the last saved chunk.

The app writes a UTF-8 text file such as 'note - transcript.txt' beside the recording. It includes the name, duration, date and speed. Recordings over five minutes use timestamps. Translation follows the original. If the folder is read-only, look for a folder-specific prefix under Documents → Voice Note Transcripts. Keep private audio and text in a private local folder. Temporary .resume and in-progress files also contain text. Avoid synced folders if you need strict offline storage.

English inside Urdu may appear in Urdu script. The app cannot label Urdu versus Punjabi. Check names and numbers. Short words near boundaries can be lost. Script filtering removes unsupported characters. It does not transliterate them. Music and noise may confuse recognition.

## Troubleshooting

- Slow computer or low memory — plug in the laptop, close other apps, choose Fast and switch translation off. Translation with Fast can hold two models. Restart before switching speed. For translation on limited RAM, start fresh with Accurate.
- File cannot be read — copy it to a writable local folder, close other apps using it and check playback. Keep the original.
- Existing transcript — select its row and choose Transcribe again. Confirm replacement only if you have a backup.
- Check free space before retrying a stopped job. Keep its .resume file beside the partial transcript.

## Build and regression tests

Use a fresh checkout on a windows-latest GitHub Actions runner. The workflow invokes build.ps1 with Python 3.11 x64, Inno Setup 6 and 7-Zip. Only the build computer needs internet. The source ZIP excludes model weights. fetch.py verifies both preconverted CTranslate2 releases against models.json. Run tests/package.ps1 only on a disposable runner.

For Linux development use Python 3.11, dependencies in requirements.in, QT_QPA_PLATFORM=offscreen and python -m pytest -q tests. Install FFmpeg on the test host for fixture generation. Run python fetch.py before python -m tests.measure or python -m tests.long_run. The latter is a separate slow integration test. Add optional local WAV files and matching UTF-8 .txt references to tests/owner_samples. Keep them out of git.

Hidden command line

    VoiceNoteTranscriber.exe --transcribe "C:\Audio\note.ogg" --out "C:\Text" [--fast] [--english-only] [--translate]

Wait for the process to exit. Zero means saved or already present. Code 2 can mean another copy is running. For a windowed build check %LOCALAPPDATA%\VoiceNoteTranscriber\last-error.txt after errors.
