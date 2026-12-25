# Licenses of everything Callense uses

Checked from each project's model card or repository. All allow free business
use. Updated every stage.

## Models

| What | Used for | License | Notes |
|---|---|---|---|
| Whisper small / medium (Systran faster-whisper conversions) | transcription | MIT | |
| Whisper large-v3-turbo (dropbox-dash faster-whisper conversion) | transcription | MIT | |
| AI4Bharat IndicConformer 600M multilingual | Hindi/Marathi transcription | MIT | Gated: the account owner must accept AI4Bharat's terms on huggingface.co once |
| Qwen3-4B-Instruct-2507 (unsloth GGUF, 4-bit) | call analysis | Apache-2.0 | |
| Gemma 4 E4B (Google, 4-bit GGUF) | candidate | Apache-2.0 | Not tested yet: 5.2 GB file is too big for an 8 GB PC |
| Phi-4-mini-instruct | candidate | MIT | Weak in Hindi and Marathi |
| Qwen2.5-3B | not used | Qwen Research License | Excluded: not free for business use |
| pyannote segmentation 3.0 (sherpa-onnx export) | who spoke when | MIT | |
| 3D-Speaker CAM++ voice model (sherpa-onnx export) | telling voices apart | Apache-2.0 | |

## Software

| What | License |
|---|---|
| llama.cpp (llama-server) | MIT |
| FFmpeg (BtbN LGPL build, run as a separate program) | LGPL-2.1+ |
| faster-whisper, CTranslate2 | MIT |
| onnxruntime | MIT |
| sherpa-onnx | Apache-2.0 |
| PyAV | BSD-3-Clause |
| numpy | BSD-3-Clause |
| soundfile | BSD-3-Clause |
| psutil | BSD-3-Clause |
| rapidfuzz | MIT |
| jiwer | Apache-2.0 |
| requests | Apache-2.0 |
| huggingface_hub (setup downloads only) | Apache-2.0 |
| pytest (tests only) | MIT |
| openpyxl (Excel file) | MIT |
| PyTorch, CPU build (only to read the AI4Bharat model's sound features) | BSD-3-Clause |
| llama.cpp CUDA build (trial on this laptop's graphics card) | MIT |
| NVIDIA CUDA runtime, cuBLAS, cuDNN (trial on this laptop's graphics card only) | NVIDIA licence: free to use and redistribute with applications; not needed on the office PC |

## Test data (in this repository)

| What | License |
|---|---|
| `testdata/standin/*_5min.m4a`, `*.ref.txt` and `testdata/formats/hindi_15s.*`, `english_short_10s.m4a` | CC-BY-4.0, from Google FLEURS |
| `testdata/standin/sample_call_transcript.txt`, `testdata/formats/silent_30s.m4a`, `broken_recording.mp3` | Made for this project (the sample call is invented; its people and numbers are not real) |

**FLEURS credit:** the clips come from FLEURS (Conneau et al., 2022, "FLEURS: Few-shot
Learning Evaluation of Universal Representations of Speech"), published by Google at
huggingface.co/datasets/google/fleurs under the Creative Commons Attribution 4.0 licence
(creativecommons.org/licenses/by/4.0). **Changes made:** short read sentences were joined
into 5-minute files and 10-15 second clips and converted to m4a, mp3, amr, aac, 3gp, ogg
and wav. The `.ref.txt` files are the FLEURS transcriptions of those sentences.
