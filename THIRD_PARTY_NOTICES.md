# Third-party notices and source links

- Google FLEURS, Conneau et al., 2022, https://huggingface.co/datasets/google/fleurs, CC BY 4.0 https://creativecommons.org/licenses/by/4.0/. The test package includes three unmodified WAVs per language and extracted normalized reference text from the English US, Urdu Pakistan and Punjabi India test splits. Renamed for tests. Synthetic format fixtures and voice.amr are derived from these files. No test recordings are installed.
- OpenAI Whisper weights, MIT, https://github.com/openai/whisper/blob/main/LICENSE. Preconverted models from https://huggingface.co/Systran/faster-whisper-large-v3 and https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo. Exact revisions in models.json.
- faster-whisper and CTranslate2, MIT, https://github.com/SYSTRAN/faster-whisper and https://github.com/OpenNMT/CTranslate2. Silero VAD, MIT, https://github.com/snakers4/silero-vad.
- Python PSF license. Qt for Python (PySide6 and Shiboken6) and Qt shared libraries, LGPLv3 or applicable module licence. https://www.qt.io/licensing/open-source-lgpl-obligations and https://download.qt.io/archive/qt/6.8/6.8.3/. Users may replace the shared LGPL libraries and reverse engineer for debugging modifications.
- PyAV BSD-3-Clause and bundled FFmpeg libraries, https://pyav.org and https://ffmpeg.org/legal.html. Verify exact FFmpeg configuration and corresponding sources before distribution.
- ONNX Runtime MIT. NumPy BSD-3-Clause. psutil BSD-3-Clause. Hugging Face tokenizers and huggingface_hub Apache 2.0. See requirements.txt for versions.
- PyInstaller GPL with bootloader exception. Inno Setup by Jordan Russell and Martijn Laan. See https://jrsoftware.org/files/is/license.txt.

The build copies available distribution licence files to licenses. This inventory still needs a release audit against the actual packaged DLLs, including LGPL sources and notices. Do not redistribute before that review.
