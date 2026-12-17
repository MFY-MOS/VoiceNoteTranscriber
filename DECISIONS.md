# Implementation decisions

- PySide6 and a read-only plain text editor use Qt text shaping and bidirectional layout. Chat language preferences do not change the app's Urdu-script requirement.
- A spawned process owns decoding and model instances. A timer drains a bounded number of messages per tick. Below-normal priority applies to the GUI worker. Power requests last only for active batches.
- PyAV resamples to 16 kHz mono float. One ten-minute buffer plus a copy bounds audio memory. Search backwards for a quiet 100 ms interval within the last 30 seconds. With no silence split at the limit. This preserves sample order but cannot guarantee word boundaries.
- Use English only on explicit override or English confidence at least 0.8. Default all other detections to Urdu. Unsupported Indic characters are removed. This can omit content.
- Use local, pinned CTranslate2 weights and runtime CPU int8. The initial release deferred prequantization. See the update below. This increases download size. Build-time curl is separate from the runtime. Offline flags disable Hugging Face traffic. The library still requires huggingface_hub imports.
- Keep a plaintext checkpoint with source identity, options, sample position and completed paragraphs. Write via a same-directory temporary file, fsync and replace. On recovery decode from the beginning and skip already recognized chunks to avoid unreliable compressed seeks. New settings restart recognition.
- Derive ETA from processed audio versus elapsed time. It can be inaccurate with silence, retries, resume and initial model load.
- The model payload exceeds a single small installer. Use Inno Setup disk spanning, a ZIP64 archive and SHA256 digests. Install in LocalAppData with a stable AppId. Keep transcripts outside installer ownership.
- GitHub Actions is the sole Windows build target. The owner supplied the dedicated MFY-MOS/VoiceNoteTranscriber repository.

## Preconverted INT8 update

Use the same pinned FP16 inputs under reference/models. Convert each two-dimensional weight with CTranslate2 4.6.0's own LinearSpec quantizer and store the row scales. Keep the original convolution kernels for CPU backends that run these in floating point. Preserve other tensors, aliases and tokenizer data. Reject unexpected binary revisions and verify hashes of both generated files against int8.json. Only models/ enters the installer. Never distribute reference/models.

Run both forms on the same Windows runner, in separate Python processes. Require identical SHA256 fingerprints of transcript and translation text on 21 public cases before publishing. This is a regression check on a finite sample. It cannot imply identical results on every possible input.
