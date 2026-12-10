#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
محرك الصوت الأكاديمي v3:
- يدعم Gemini 3.8 Flash TTS (عبر GEMINI_API_KEY المجاني من Google AI Studio) بأعلى جودة استوديو.
- يطبّق قاموس النطق الإلزامي (engine/pronunciation.json) قبل التوليد.
- يتراجع تلقائيًا إلى edge-tts إذا لم يكن GEMINI_API_KEY مضافًا بعد، لضمان التشغيل الفوري.
"""

import argparse
import asyncio
import json
import os
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent
PRONUNCIATION_FILE = ROOT_DIR / "engine" / "pronunciation.json"


def apply_pronunciation_dict(text: str, pron_dict: Dict[str, str]) -> str:
    for src, dst in pron_dict.items():
        text = text.replace(src, dst)
    return text


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def generate_segment_gemini_tts(
    text: str,
    out_mp3: Path,
    model_name: str,
    voice_name: str,
) -> None:
    """توليد صوت عبر Gemini 3.8 Flash TTS (google-genai SDK)."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    style_instruction = (
        "Speak as a calm, articulate, authoritative university computer science professor "
        "explaining in clear Modern Standard Arabic with natural pauses and emphasis."
    )

    try:
        response = client.models.generate_content(
            model=model_name,
            contents=[{
                "role": "user",
                "parts": [{
                    "text": text,
                    "speech_metadata": {"style": style_instruction},
                }],
            }],
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)
                    )
                ),
            ),
        )
    except Exception:
        # توافق احتياطي مع صيغة النص المباشر
        response = client.models.generate_content(
            model=model_name,
            contents=text,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)
                    )
                ),
            ),
        )

    audio_bytes = None
    mime_type = "audio/pcm"
    for cand in getattr(response, "candidates", []) or []:
        for part in getattr(cand.content, "parts", []) or []:
            if getattr(part, "inline_data", None) and part.inline_data.data:
                audio_bytes = part.inline_data.data
                mime_type = part.inline_data.mime_type or "audio/pcm"
                break
        if audio_bytes:
            break

    if not audio_bytes:
        raise RuntimeError("لم يُرجع Gemini TTS بيانات صوتية.")

    raw_tmp = out_mp3.with_suffix(".raw")
    if "pcm" in mime_type.lower() or "l16" in mime_type.lower():
        wav_tmp = out_mp3.with_suffix(".wav")
        with wave.open(str(wav_tmp), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            wf.writeframes(audio_bytes)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(wav_tmp), "-c:a", "libmp3lame", "-b:a", "160k", str(out_mp3)],
            check=True,
        )
        wav_tmp.unlink(missing_ok=True)
    else:
        raw_tmp.write_bytes(audio_bytes)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(raw_tmp), "-c:a", "libmp3lame", "-b:a", "160k", str(out_mp3)],
            check=True,
        )
        raw_tmp.unlink(missing_ok=True)


async def generate_segment_edge_tts(text: str, out_mp3: Path, voice: str) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate="-8%")
    await comm.save(str(out_mp3))


async def build_audio(
    lesson_path: Path,
    out_audio: Path,
    out_timeline: Path,
    tts_engine: str,
    gemini_model: str,
    gemini_voice: str,
    edge_voice: str,
    dry_run: bool,
) -> None:
    lesson = json.loads(lesson_path.read_text(encoding="utf-8"))
    pron_dict = json.loads(PRONUNCIATION_FILE.read_text(encoding="utf-8")) if PRONUNCIATION_FILE.exists() else {}
    fps = int(lesson.get("fps", 30))

    if dry_run:
        cursor = 0.0
        segs = []
        for s in lesson["segments"]:
            dur = 8.0
            segs.append({
                "id": s["id"],
                "citation": s["citation"],
                "caption": s["caption"],
                "start": cursor,
                "speech_end": cursor + 7.3,
                "end": cursor + dur,
                "startFrame": int(round(cursor * fps)),
                "endFrame": int(round((cursor + dur) * fps)),
            })
            cursor += dur
        timeline = {
            "lesson_id": lesson["lesson_id"],
            "course": lesson["course"],
            "module_badge": lesson["module_badge"],
            "title": lesson["title"],
            "textbook_ref": lesson["textbook_ref"],
            "fps": fps,
            "totalDuration": cursor,
            "durationInFrames": int(round(cursor * fps)),
            "hasAudio": False,
            "segments": segs,
        }
        out_timeline.parent.mkdir(parents=True, exist_ok=True)
        out_timeline.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"✓ Dry-run ناجح لمحرك الصوت v3: {out_timeline}")
        return

    use_gemini = (tts_engine == "gemini") and bool(os.environ.get("GEMINI_API_KEY", "").strip())
    if tts_engine == "gemini" and not use_gemini:
        print("⚠ لم يُعثر على GEMINI_API_KEY في Secrets — التراجع التلقائي إلى edge-tts المحسّن.")

    work_dir = out_audio.parent / "_audio_parts"
    work_dir.mkdir(parents=True, exist_ok=True)

    timeline_segments: List[Dict[str, Any]] = []
    concat_parts: List[Path] = []
    cursor = 0.0

    for idx, seg in enumerate(lesson["segments"], start=1):
        seg_id = seg["id"]
        spoken = apply_pronunciation_dict(seg["spoken"], pron_dict)
        raw_mp3 = work_dir / f"{idx:02d}_{seg_id}.mp3"
        padded_mp3 = work_dir / f"{idx:02d}_{seg_id}_pad.mp3"
        pause_after = float(seg.get("pause_after", 0.65))

        if use_gemini:
            print(f"[Gemini 3.8 TTS {idx}/{len(lesson['segments'])}] {seg_id}")
            try:
                generate_segment_gemini_tts(spoken, raw_mp3, gemini_model, gemini_voice)
            except Exception as exc:
                print(f"⚠ تعذّر Gemini TTS للمقطع {seg_id} ({exc}) — استخدام edge-tts بديلًا.")
                await generate_segment_edge_tts(spoken, raw_mp3, edge_voice)
        else:
            print(f"[Edge TTS {idx}/{len(lesson['segments'])}] {seg_id}")
            await generate_segment_edge_tts(spoken, raw_mp3, edge_voice)

        speech_dur = ffprobe_duration(raw_mp3)
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-i", str(raw_mp3),
                "-af", f"apad=pad_dur={pause_after}",
                "-c:a", "libmp3lame", "-b:a", "160k",
                str(padded_mp3),
            ],
            check=True,
        )
        total_dur = ffprobe_duration(padded_mp3)

        timeline_segments.append({
            "id": seg_id,
            "citation": seg["citation"],
            "caption": seg["caption"],
            "start": round(cursor, 3),
            "speech_end": round(cursor + speech_dur, 3),
            "end": round(cursor + total_dur, 3),
            "startFrame": int(round(cursor * fps)),
            "endFrame": int(round((cursor + total_dur) * fps)),
        })
        concat_parts.append(padded_mp3)
        cursor += total_dur

    list_file = work_dir / "concat.txt"
    list_file.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in concat_parts) + "\n",
        encoding="utf-8",
    )
    out_audio.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0",
            "-i", str(list_file),
            "-c:a", "libmp3lame", "-b:a", "160k",
            str(out_audio),
        ],
        check=True,
    )

    timeline = {
        "lesson_id": lesson["lesson_id"],
        "course": lesson["course"],
        "module_badge": lesson["module_badge"],
        "title": lesson["title"],
        "textbook_ref": lesson["textbook_ref"],
        "fps": fps,
        "totalDuration": round(cursor, 3),
        "durationInFrames": max(30, int(round(cursor * fps))),
        "hasAudio": True,
        "segments": timeline_segments,
    }
    out_timeline.parent.mkdir(parents=True, exist_ok=True)
    out_timeline.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.rmtree(work_dir, ignore_errors=True)
    print(f"✓ اكتمل الصوت ({cursor:.1f}s) وتوقيت Remotion: {out_timeline}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lesson", required=True)
    parser.add_argument("--out-audio", default="studio/public/narration.mp3")
    parser.add_argument("--out-timeline", default="studio/timeline.json")
    parser.add_argument("--tts-engine", choices=["gemini", "edge"], default="gemini")
    parser.add_argument("--gemini-model", default="gemini-3.8-flash-tts")
    parser.add_argument("--gemini-voice", default="Charon")
    parser.add_argument("--edge-voice", default="ar-SA-HamedNeural")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    asyncio.run(
        build_audio(
            lesson_path=Path(args.lesson),
            out_audio=Path(args.out_audio),
            out_timeline=Path(args.out_timeline),
            tts_engine=args.tts_engine,
            gemini_model=args.gemini_model,
            gemini_voice=args.gemini_voice,
            edge_voice=args.edge_voice,
            dry_run=args.dry_run,
        )
    )


if __name__ == "__main__":
    main()
