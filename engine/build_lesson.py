#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
محرك إنتاج الفيديوهات الأكاديمية (Academic Video Factory Engine v2.0)
- بوابة 1: تحقق صارم من وجود مرجع علمي (citation) لكل مقطع ونسبة التشكيل الصوتي.
- بوابة 2 (audio_qa): توليد الصوت واستخراج توقيت كل كلمة (WordBoundary) + لقطات فحص (Keyframes).
- بوابة 3 (full_video): تصيير 1080p @ 24fps متزامن مع الكلمات والمعادلات.
"""

import argparse
import asyncio
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = ROOT_DIR / "engine" / "templates"
WIDTH = 1920
HEIGHT = 1080

ARABIC_DIACRITICS_RE = re.compile(r"[\u064B-\u0652\u0670]")


def strip_diacritics(text: str) -> str:
    return ARABIC_DIACRITICS_RE.sub("", text)


def validate_lesson(lesson: Dict[str, Any]) -> List[str]:
    """البوابة الأولى (Gate 1): التحقق من الصرامة الأكاديمية والتوثيق والتشكيل."""
    required_keys = [
        "lesson_id", "course", "module_badge", "title",
        "textbook_ref", "visual_template", "learning_objectives", "segments",
    ]
    for key in required_keys:
        if key not in lesson or not lesson[key]:
            raise ValueError(f"حقل أكاديمي إلزامي مفقود في ملف الدرس: {key}")

    template_path = TEMPLATES_DIR / lesson["visual_template"]
    if not template_path.exists():
        raise FileNotFoundError(f"قالب المشهد غير موجود: {template_path}")

    warnings: List[str] = []
    for idx, seg in enumerate(lesson["segments"], start=1):
        for field in ("id", "citation", "caption", "spoken"):
            if not seg.get(field):
                raise ValueError(f"المقطع #{idx} يفتقد الحقل الإلزامي: {field}")

        spoken = seg["spoken"]
        diacritic_count = len(ARABIC_DIACRITICS_RE.findall(spoken))
        letter_count = len(re.findall(r"[\u0621-\u064A]", spoken))
        ratio = diacritic_count / max(letter_count, 1)
        if ratio < 0.25:
            warnings.append(
                f"تحذير تشكيل في المقطع {seg['id']}: نسبة الحركات {ratio:.0%} (يُفضّل >= 25%)."
            )

    return warnings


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


async def generate_audio_and_word_timings(
    lesson: Dict[str, Any],
    voice: str,
    work_dir: Path,
) -> Dict[str, Any]:
    """توليد الصوت واستخراج التوقيت الدقيق لكل كلمة (WordBoundary)."""
    import edge_tts

    audio_dir = work_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    tts_rate = lesson.get("tts_rate", "-10%")

    timeline_segments: List[Dict[str, Any]] = []
    concat_parts: List[Path] = []
    cursor = 0.0

    for idx, seg in enumerate(lesson["segments"], start=1):
        seg_id = seg["id"]
        raw_mp3 = audio_dir / f"{idx:02d}_{seg_id}.mp3"
        padded_mp3 = audio_dir / f"{idx:02d}_{seg_id}_pad.mp3"
        pause_after = float(seg.get("pause_after", 0.60))

        print(f"[صوت {idx}/{len(lesson['segments'])}] توليد + توقيت الكلمات: {seg_id}")
        comm = edge_tts.Communicate(
            text=seg["spoken"],
            voice=voice,
            rate=tts_rate,
            boundary="WordBoundary",
        )

        words: List[Dict[str, Any]] = []
        with open(raw_mp3, "wb") as f:
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    start_s = chunk["offset"] / 10_000_000.0
                    dur_s = chunk["duration"] / 10_000_000.0
                    words.append({
                        "text": chunk["text"],
                        "plain": strip_diacritics(chunk["text"]),
                        "start": round(cursor + start_s, 3),
                        "end": round(cursor + start_s + dur_s, 3),
                    })

        speech_dur = ffprobe_duration(raw_mp3)

        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-i", str(raw_mp3),
                "-af", f"apad=pad_dur={pause_after}",
                "-c:a", "libmp3lame", "-b:a", "128k",
                str(padded_mp3),
            ],
            check=True,
        )
        total_seg_dur = ffprobe_duration(padded_mp3)

        timeline_segments.append({
            "id": seg_id,
            "citation": seg["citation"],
            "caption": seg["caption"],
            "spoken": seg["spoken"],
            "start": round(cursor, 3),
            "speech_end": round(cursor + speech_dur, 3),
            "end": round(cursor + total_seg_dur, 3),
            "words": words,
        })
        concat_parts.append(padded_mp3)
        cursor += total_seg_dur

    list_file = audio_dir / "concat.txt"
    list_file.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in concat_parts) + "\n",
        encoding="utf-8",
    )
    full_audio = work_dir / f"{lesson['lesson_id']}_audio_qa.mp3"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0",
            "-i", str(list_file),
            "-c:a", "libmp3lame", "-b:a", "128k",
            str(full_audio),
        ],
        check=True,
    )

    timeline = {
        "lesson_id": lesson["lesson_id"],
        "course": lesson["course"],
        "module_badge": lesson["module_badge"],
        "title": lesson["title"],
        "textbook_ref": lesson["textbook_ref"],
        "voice": voice,
        "total_duration": round(cursor, 3),
        "segments": timeline_segments,
    }
    timeline_path = work_dir / f"{lesson['lesson_id']}_timeline.json"
    timeline_path.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "timeline": timeline,
        "timeline_path": timeline_path,
        "audio_path": full_audio,
    }


def build_scene_html(lesson: Dict[str, Any], timeline: Dict[str, Any], work_dir: Path) -> Path:
    template_path = TEMPLATES_DIR / lesson["visual_template"]
    html = template_path.read_text(encoding="utf-8")
    html = html.replace("__TIMELINE_JSON__", json.dumps(timeline, ensure_ascii=False))
    scene_path = work_dir / "scene.html"
    scene_path.write_text(html, encoding="utf-8")
    return scene_path


async def render_keyframes(scene_html: Path, timeline: Dict[str, Any], out_dir: Path) -> List[Path]:
    from playwright.async_api import async_playwright

    kf_dir = out_dir / "keyframes"
    kf_dir.mkdir(parents=True, exist_ok=True)
    saved: List[Path] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        await page.goto(scene_html.resolve().as_uri(), wait_until="networkidle")
        await page.evaluate("() => document.fonts.ready")

        for idx, seg in enumerate(timeline["segments"], start=1):
            mid_t = seg["start"] + (seg["speech_end"] - seg["start"]) * 0.65
            await page.evaluate(f"window.setSceneTime({mid_t:.4f})")
            out_png = kf_dir / f"kf_{idx:02d}_{seg['id']}.png"
            await page.screenshot(path=str(out_png), type="png")
            saved.append(out_png)
            print(f"[لقطة فحص] ✓ {out_png.name} (t={mid_t:.2f}s)")

        await browser.close()
    return saved


async def render_full_video(
    scene_html: Path,
    timeline: Dict[str, Any],
    audio_path: Path,
    out_mp4: Path,
    fps: int,
) -> None:
    from playwright.async_api import async_playwright

    total_duration = float(timeline["total_duration"])
    total_frames = int(total_duration * fps) + 1
    print(f"[تصيير 1080p] إجمالي الإطارات: {total_frames} إطار ({total_duration:.2f} ثانية @ {fps}fps)")

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-framerate", str(fps),
        "-i", "-",
        "-i", str(audio_path),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-shortest",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        await page.goto(scene_html.resolve().as_uri(), wait_until="networkidle")
        await page.evaluate("() => document.fonts.ready")

        for frame_idx in range(total_frames):
            t = frame_idx / fps
            await page.evaluate(f"window.setSceneTime({t:.4f})")
            jpg = await page.screenshot(type="jpeg", quality=90)
            proc.stdin.write(jpg)
            if frame_idx % (fps * 5) == 0 or frame_idx == total_frames - 1:
                pct = (frame_idx + 1) / total_frames * 100
                print(f"  ↳ التقدم: {pct:5.1f}% ({frame_idx + 1}/{total_frames})")

        await browser.close()

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"فشل ffmpeg برمز خروج {ret}")


async def main() -> None:
    parser = argparse.ArgumentParser(description="محرك إنتاج الفيديوهات الأكاديمية v2")
    parser.add_argument("--lesson", required=True, help="مسار ملف الدرس JSON")
    parser.add_argument("--mode", choices=["audio_qa", "full_video"], default="audio_qa")
    parser.add_argument("--voice", default="ar-SA-HamedNeural")
    parser.add_argument("--out-dir", default="dist")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    lesson_path = Path(args.lesson)
    lesson = json.loads(lesson_path.read_text(encoding="utf-8"))

    warnings = validate_lesson(lesson)
    for w in warnings:
        print(f"⚠ {w}")
    print(f"✓ البوابة 1 (التوثيق والبنية): نجح للدرس «{lesson['title']}» ({len(lesson['segments'])} مقاطع موثقة)")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        mock_timeline = {
            "lesson_id": lesson["lesson_id"],
            "course": lesson["course"],
            "module_badge": lesson["module_badge"],
            "title": lesson["title"],
            "textbook_ref": lesson["textbook_ref"],
            "voice": args.voice,
            "total_duration": len(lesson["segments"]) * 6.0,
            "segments": [
                {
                    "id": s["id"],
                    "citation": s["citation"],
                    "caption": s["caption"],
                    "spoken": s["spoken"],
                    "start": i * 6.0,
                    "speech_end": i * 6.0 + 5.3,
                    "end": (i + 1) * 6.0,
                    "words": [],
                }
                for i, s in enumerate(lesson["segments"])
            ],
        }
        scene_path = build_scene_html(lesson, mock_timeline, out_dir)
        print(f"✓ Dry-run ناجح: {scene_path}")
        return

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError(f"الأداة {tool} غير مثبتة على النظام.")

    work_dir = out_dir / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)

    audio_result = await generate_audio_and_word_timings(lesson, args.voice, work_dir)
    timeline = audio_result["timeline"]
    audio_path = audio_result["audio_path"]
    timeline_path = audio_result["timeline_path"]

    final_audio = out_dir / audio_path.name
    final_timeline = out_dir / timeline_path.name
    shutil.copy2(audio_path, final_audio)
    shutil.copy2(timeline_path, final_timeline)

    scene_html = build_scene_html(lesson, timeline, work_dir)

    if args.mode == "audio_qa":
        await render_keyframes(scene_html, timeline, out_dir)
        print("\n============================================================")
        print(f"✓ اكتمل فحص الجودة السريع (audio_qa): {lesson['lesson_id']}")
        print(f"  • الصوت للمراجعة   : {final_audio}")
        print(f"  • توقيت الكلمات    : {final_timeline}")
        print(f"  • اللقطات المفتاحية : {out_dir / 'keyframes'}")
        print("============================================================")
    else:
        fps = int(lesson.get("fps", 24))
        final_mp4 = out_dir / f"{lesson['lesson_id']}_1080p.mp4"
        await render_full_video(scene_html, timeline, audio_path, final_mp4, fps=fps)
        size_mb = final_mp4.stat().st_size / (1024 * 1024)
        print("\n============================================================")
        print(f"✓ اكتمل تصيير الفيديو الأكاديمي: {final_mp4}")
        print(f"  • المدة : {timeline['total_duration']:.1f} ثانية | الحجم: {size_mb:.2f} MB")
        print("============================================================")

    shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(main())
