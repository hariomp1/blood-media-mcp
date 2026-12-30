# Tool Reference (v0.1.0 Spec)

Tool failures set `isError` and return a structured `{ "code": string, "message": string }` with a code from `MediaError` (`INVALID_INPUT`, `UNSAFE_PATH`, `SAME_INPUT_OUTPUT`, `BINARY_MISSING`, `PROCESS_FAILED`, `PARSE_ERROR`).

Use local file paths. The write tools return `output_path` and `size_bytes`. They overwrite existing regular files with FFmpeg's `-y` flag, reject output symlinks and check for aliases of the input before launch.

## 1. `probe_media`
Inspect container format, duration, codecs, resolution, frame rate, and audio channels via `ffprobe`.

- **Required:** `input_path` (string)
- **Underlying command:** `ffprobe -v quiet -print_format json -show_format -show_streams <input_path>`
- **Example prompt:** *"Inspect `raw_clip.mp4` and tell me its resolution, frame rate, duration, and audio sample rate."*

## 2. `detect_silence`
Locate quiet pauses in audio/video using FFmpeg's `silencedetect` filter.

- **Required:** `input_path` (string)
- **Optional:**
  - `noise_db` (number, `-90` to `0`, default `-30`)
  - `min_duration_sec` (number, `0.05` to `60`, default `0.6`)
- **Returns:** Array of `{ "start_sec": number, "end_sec": number, "duration_sec": number }`
- If the last start has no matching end, the segment also includes `"open": true`. Its end equals its start and its duration is zero because the actual end is unknown.
- **Example prompt:** *"Find every pause longer than 0.8 seconds below -35 dB in `podcast.wav`."*

## 3. `trim_clip`
Stream-copy trim between two timestamps without re-encoding.

- **Required:** `input_path` (string), `output_path` (string, must differ from `input_path`), `start_sec` (`>= 0`), `end_sec` (`> start_sec`)
- **Example prompt:** *"Trim `interview.mp4` from 12.5s to 58.0s into `clip_01.mp4` without re-encoding."*

## 4. `normalize_audio`
Apply single-pass EBU R128 loudness normalization via FFmpeg `loudnorm`.

- **Required:** `input_path` (string), `output_path` (string)
- **Optional:** `target_lufs` (`-36` to `-5`, default `-16`), `true_peak_db` (`-9` to `0`, default `-1.5`), `lra` (`1` to `20`, default `11`)
- **Example prompt:** *"Normalize `voiceover.wav` to -14 LUFS and save as `voiceover_norm.wav`."*

## 5. `export_vertical`
Convert landscape or square video into a `9:16` vertical H.264/AAC MP4 using center scale-and-crop.

- **Required:** `input_path` (string), `output_path` (string)
- **Optional:** `width` (even int `360..2160`, default `1080`), `height` (even int `640..3840`, default `1920`), `crf` (int `14..35`, default `20`)
- **Example prompt:** *"Export `clip_01.mp4` as a 1080x1920 vertical MP4 at CRF 19 to `clip_01_vertical.mp4`."*
