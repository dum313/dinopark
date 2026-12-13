"""Локальное сравнение MP3 с репликами. Различия Whisper требуют проверки на слух."""
import argparse
import difflib
import json
import os
import re
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

import numpy as np
from faster_whisper import WhisperModel
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def normalize(text):
    return re.findall(r"[а-яa-z0-9]+", text.lower().replace("ё", "е").replace("+", ""))


def check(model, key, text):
    path = ROOT / "voice" / f"{key}.mp3"
    row = {"id": key, "expected": text.replace("+", "")}
    try:
        samples = np.frombuffer(subprocess.check_output([
            'ffmpeg','-v','error','-i',str(path),'-ar','16000','-ac','1','-f','f32le','-'
        ]), dtype='<f4').copy()
        if not samples.size or np.max(np.abs(samples)) < 0.01:
            raise ValueError("Нет слышимого сигнала")
        row["seconds"] = round(samples.size / 16000, 3)
        row["peak"] = round(float(np.abs(samples).max()), 3)
        segments, _ = model.transcribe(
            samples, language="ru", beam_size=3, temperature=0,
            condition_on_previous_text=False, without_timestamps=True,
        )
        heard = "".join(s.text for s in segments).strip()
        row["heard"] = heard
        expected_words, heard_words = normalize(text), normalize(heard)
        row["match"] = expected_words == heard_words
        if not row["match"]:
            row["diff"] = [
                part for part in difflib.ndiff(expected_words, heard_words)
                if part[0] in "+-"
            ]
        if not heard_words:
            row["error"] = "Речь не распознана"
    except (OSError, ValueError, RuntimeError) as exc:
        row["error"] = str(exc)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("small", "medium"), default="small")
    parser.add_argument("keys", nargs="*", help="Проверить только указанные реплики")
    args = parser.parse_args()
    lines = json.loads((ROOT / "src/lines.json").read_text(encoding="utf-8"))
    keys = args.keys or list(lines)
    if not keys or not set(keys).issubset(lines):
        parser.error("Пустой список или неизвестный ключ")
    model = WhisperModel(args.model, local_files_only=True, device="cpu",
                         compute_type="int8", cpu_threads=4)
    report = []
    for key in keys:
        item = check(model, key, lines[key])
        report.append(item)
        if not item.get("match"):
            print(key, item.get("error") or " ".join(item["diff"]), flush=True)
    out = ROOT / "build" / f"voice-check-{args.model}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    errors = sum("error" in r for r in report)
    print(f"Всего {len(report)}, точных совпадений {sum(bool(r.get('match')) for r in report)}, ошибок {errors}")
    print(out)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
