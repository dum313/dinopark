## English narration

The 130 prompts in [src/lines.en.json](../src/lines.en.json) were adapted for young listeners and rendered locally with [Piper](https://github.com/OHF-Voice/piper1-gpl), using the [en_US-ljspeech-high voice](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ljspeech/high). The [Piper Voices repository](https://huggingface.co/rhasspy/piper-voices) lists the MIT license. The [voice card](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ljspeech/high/MODEL_CARD) credits the public-domain [LJ Speech dataset](https://keithito.com/LJ-Speech-Dataset/) by Keith Ito and Linda Johnson. The game ships synthesized speech. Neither the training recordings nor the model or speech engine is included or required at runtime.

To regenerate the prompts, install FFmpeg and Python packages `piper-tts==1.8.0` and `numpy`. Place `en_US-ljspeech-high.onnx` and its sibling `en_US-ljspeech-high.onnx.json` in the same local directory. Set `PIPER_EN_MODEL` to the ONNX path and run `python3 scripts/narrate_en.py`. Pass line IDs as optional arguments to render just those clips.

| File | SHA-256 |
| --- | --- |
| en_US-ljspeech-high.onnx | `5d4f08ba6a2a48c44592eed3ce56bf85e9de3dd4e20df90541ae68a8310c029a` |
| en_US-ljspeech-high.onnx.json | `7e1f4634af596d83cca997fb7a931ba80b70f8a316a2655ee69c55365e0ace14` |
