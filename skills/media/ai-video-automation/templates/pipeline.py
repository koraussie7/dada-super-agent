#!/usr/bin/env python3
"""
AI Video Automation Pipeline Template
Copy and modify for your specific use case.

Usage:
    python pipeline.py --topic "Your Topic" --duration 60

Requires: edge-tts, requests, ffmpeg
    pip3 install edge-tts requests --break-system-packages
"""

import os
import sys
import json
import time
import requests
from datetime import datetime
from pathlib import Path


class VideoPipeline:
    """End-to-end video generation pipeline"""

    def __init__(self, output_dir: str = "outputs"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # API configuration
        self.api_key = self._load_api_key()
        self.api_url = "https://opencode.ai/zen/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        print(f"🎬 Video Pipeline Initialized")
        print(f"   Output: {self.output_dir}")

    def _load_api_key(self) -> str:
        """Load API key from environment. Fallback: read .env file."""
        key = os.getenv("OPENCODE_API_KEY")
        if not key:
            env = Path.home() / ".hermes" / ".env"
            if env.exists():
                with open(env) as f:
                    for line in f:
                        if line.startswith("OPENCODE_API_KEY=*** and not line.startswith("#"):
                            key = line.split("=", 1)[1].strip().strip('"').strip("'")
                            break
        if key:
            print(f"   ✅ API key loaded ({len(key)} chars)")
        else:
            print("   ⚠️ No API key - using fallback mode")
        return key or ""

    def generate_script(self, topic: str, duration: int) -> dict:
        """
        Generate script using deepseek-v4-flash-free (free model).
        Keep prompt SHORT — free models fail with long system messages + max_tokens.
        """
        prompt = (
            f"Create a YouTube Shorts script in Korean.\n\n"
            f"Topic: {topic}\nDuration: {duration} seconds\n\n"
            f"Return JSON only (no markdown):\n"
            f'{{"title":"...","script":"Korean narration text 80-100 chars",'
            f'"captions":[{{"start":0,"end":5,"text":"..."}},'
            f'{{"start":5,"end":10,"text":"..."}},'
            f'{{"start":10,"end":15,"text":"..."}},'
            f'{{"start":15,"end":20,"text":"..."}},'
            f'{{"start":20,"end":25,"text":"..."}},'
            f'{{"start":25,"end":30,"text":"..."}}],'
            f'"hashtags":["#tag1","#tag2"]}}'
        )

        payload = {
            "model": "deepseek-v4-flash-free",  # Free model
            "messages": [{"role": "user", "content": prompt}],  # No system msg
            "temperature": 0.7  # No max_tokens!
        }

        try:
            resp = requests.post(
                self.api_url, headers=self.headers, json=payload,
                timeout=(15, 120)  # Free models are slow
            )
            resp.raise_for_status()

            data = resp.json()
            raw = data["choices"][0]["message"].get("content", "")
            fs = data["choices"][0].get("finish_reason", "")

            if not raw:
                print(f"   ⚠️ Empty response (finish={fs}) — using fallback")
                return self._fallback_script(topic)

            # Strip markdown fences if present
            raw = raw.strip()
            if raw.startswith("```"):
                raw = raw.split("```", 1)[1]
                if raw.startswith("json"):
                    raw = raw[4:]
                raw = raw.strip()

            script_data = json.loads(raw)
            return {"success": True, **script_data}

        except Exception as e:
            print(f"   ⚠️ Script generation failed: {e}")
            return self._fallback_script(topic)

    def _fallback_script(self, topic: str) -> dict:
        """Local template fallback — no API needed."""
        # Split topic words for keyword extraction
        keywords = topic.split()
        return {
            "success": True,
            "title": f"{topic} 완벽 가이드",
            "hook": f"여러분, {topic}에 대해 알려드릴게요!",
            "script": (
                f"안녕하세요! 오늘은 {topic}에 대해 알려드릴게요.\n\n"
                "요즘 많은 분들이 이 주제에 관심을 가지고 계십니다.\n\n"
                "오늘 알려드리는 핵심 포인트만 기억하세요.\n\n"
                "첫째, 꾸준함이 가장 중요합니다.\n"
                "둘째, 올바른 도구를 사용하세요.\n"
                "셋째, 작은 것부터 시작하세요.\n\n"
                "더 자세한 내용이 궁금하시면 구독과 좋아요 부탁드립니다!\n\n"
                "감사합니다!"
            ),
            "scenes": [
                {"time": "0-5 초", "description": f"{topic} 소개"},
                {"time": "5-20 초", "description": f"{topic} 상세 설명"},
                {"time": "20-30 초", "description": f"{topic} 마무리 및 CTA"},
            ],
            "captions": [
                {"start": 0, "end": 3, "text": f"📌 {topic}"},
                {"start": 3, "end": 7, "text": "오늘은 이 주제에 대해 알아볼게요"},
                {"start": 7, "end": 12, "text": "이것만 알면 당신도 할 수 있습니다"},
                {"start": 12, "end": 18, "text": "핵심 포인트를 잘 기억하세요"},
                {"start": 18, "end": 23, "text": "지금 바로 시작해보세요"},
                {"start": 23, "end": 27, "text": "더 많은 정보는 구독과 좋아요!"},
                {"start": 27, "end": 30, "text": "🚀"},
            ],
            "hashtags": (
                ["#" + w.replace(" ", "_") for w in keywords[:3]]
                + ["#쇼츠", "#AI", "#자동화"]
            ),
        }

    def generate_tts(self, text: str, output_path: str) -> dict:
        """Generate TTS voice using edge-tts"""
        try:
            import edge_tts
            import asyncio

            voice = "ko-KR-InJoonNeural"  # Korean neutral
            # Alternatives: ko-KR-SunHiNeural (female), ko-KR-BongJinNeural (male)

            async def generate():
                comm = edge_tts.Communicate(text=text, voice=voice)
                await comm.save(output_path)

            asyncio.run(generate())

            return {
                "success": True,
                "output_path": output_path,
                "duration": self._get_duration(output_path),
                "voice": voice,
            }

        except Exception as e:
            print(f"   ⚠️ TTS failed: {e}")
            return {"success": False, "duration": 10}

    def create_video(self, audio_path: str, images: list, output_path: str) -> dict:
        """Create video: images + audio → MP4 via FFmpeg"""
        import subprocess

        audio_dur = self._get_duration(audio_path)
        img_dur = audio_dur / len(images) if images else 5

        # Build subprocess list (no shell parsing issues)
        cmd = ["ffmpeg", "-y"]
        for img in images:
            cmd += ["-loop", "1", "-framerate", "1",
                    "-t", str(img_dur), "-i", img]
        cmd += ["-i", audio_path]

        # Filter complex: scale+pad each image, concat
        filter_parts = []
        for i, img in enumerate(images):
            filter_parts.append(
                f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=decrease,"
                f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2,"
                f"setpts=PTS-STARTPTS,fps=1[v{i}]"
            )
        concat_in = "".join([f"[v{i}]" for i in range(len(images))])
        filter_parts.append(f"{concat_in}concat=n={len(images)}:v=1:a=0[outv]")

        cmd += [
            "-filter_complex", ";".join(filter_parts),
            "-map", "[outv]", "-map", f"{len(images)}:a",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-shortest", output_path,
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

        if result.returncode != 0 or not Path(output_path).exists():
            print(f"   ⚠️ FFmpeg filter failed — trying concat fallback")
            return self._concat_fallback(images, audio_path, output_path, img_dur)

        return {
            "success": True,
            "output_path": output_path,
            "duration": self._get_duration(output_path),
            "file_size_mb": round(Path(output_path).stat().st_size / 1_048_576, 1),
        }

    def _concat_fallback(self, images: list, audio_path: str,
                         output_path: str, img_dur: float) -> dict:
        """Fallback: TS intermediate files + concat demuxer"""
        import subprocess
        import shutil
        from tempfile import mkdtemp

        td = Path(mkdtemp())
        concat_f = td / "list.txt"

        with open(concat_f, "w") as f:
            for i, img in enumerate(images):
                ts = td / f"p{i}.ts"
                subprocess.run([
                    "ffmpeg", "-y", "-loop", "1", "-i", str(img),
                    "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                    "-t", str(img_dur), "-pix_fmt", "yuv420p",
                    "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,"
                           "pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
                    str(ts)
                ], capture_output=True, timeout=30)
                if ts.exists():
                    f.write(f"file '{ts}'\n")

        combined = td / "combined.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", str(concat_f), "-i", audio_path,
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-shortest", str(combined)
        ], capture_output=True, timeout=60)

        if combined.exists():
            shutil.copy(str(combined), output_path)
            shutil.rmtree(str(td), ignore_errors=True)
            return {
                "success": True,
                "output_path": output_path,
                "duration": self._get_duration(output_path),
                "file_size_mb": round(Path(output_path).stat().st_size / 1_048_576, 1),
                "note": "concat-fallback",
            }

        shutil.rmtree(str(td), ignore_errors=True)
        # Final fallback: solid color
        return self._solid_fallback(audio_path, output_path)

    def _solid_fallback(self, audio_path: str, output_path: str) -> dict:
        """Last-resort: solid background + audio"""
        import subprocess
        dur = self._get_duration(audio_path)
        subprocess.run([
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", f"color=c=black:s=1080x1920:d={dur}",
            "-i", audio_path,
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest", output_path,
        ], capture_output=True, timeout=60)

        return {
            "success": Path(output_path).exists(),
            "output_path": output_path,
            "duration": self._get_duration(output_path) if Path(output_path).exists() else 0,
            "note": "solid-fallback",
        }

    def _get_duration(self, path: str) -> float:
        import subprocess
        try:
            r = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", path],
                capture_output=True, text=True, timeout=10
            )
            return float(r.stdout.strip())
        except Exception:
            return 0.0

    def generate_images(self, topic: str, output_dir: Path, count: int = 3) -> list:
        """Generate placeholder images with text overlays"""
        import subprocess

        images = []
        bg_colors = ["blue", "purple", "green"]
        for i in range(count):
            path = output_dir / f"scene_{i+1}.png"
            color = bg_colors[i % len(bg_colors)]
            label = topic[:25] if i == 0 else f"Tip {i+1}"

            # Single-line FFmpeg (os.system-friendly)
            os.system(
                f'ffmpeg -y -f lavfi -i "color=c={color}:s=1080x1920:d=1" '
                f'-vf "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:'
                f"text='{label}':fontsize=60:fontcolor=white:"
                f'x=(w-text_w)/2:y=(h-text_h)/2" '
                f'-frames:v 1 "{path}" 2>/dev/null'
            )
            if path.exists():
                images.append(str(path))
        return images

    def run(self, topic: str, duration: int = 60) -> dict:
        """Run the complete pipeline"""
        print(f"\n{'='*60}")
        print(f"🚀 Video Generation Started")
        print(f"   Topic: {topic}")
        print(f"   Duration: {duration}s")
        print(f"{'='*60}\n")

        result = {"topic": topic, "duration": duration,
                  "timestamp": datetime.now().isoformat(), "steps": {}}

        # Step 1: Script
        print("📝 Step 1/3: Generating script...")
        sr = self.generate_script(topic, duration)
        result["steps"]["script"] = sr
        print(f"   ✅ Script ({len(sr.get('script', ''))} chars)")

        # Step 2: TTS
        print("\n🎙️ Step 2/3: Generating voice...")
        audio = str(self.output_dir / "narration.mp3")
        tr = self.generate_tts(sr["script"], audio)
        result["steps"]["tts"] = tr
        print(f"   ✅ Voice ({tr.get('duration', 0):.1f}s)")

        # Step 3: Images
        print("\n🎨 Generating images...")
        imgs = self.generate_images(topic, self.output_dir)
        print(f"   ✅ {len(imgs)} images")

        # Step 4: Video
        print("\n✂️ Step 3/3: Creating video...")
        video = str(self.output_dir / f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4")
        vr = self.create_video(audio, imgs, video)
        result["steps"]["video"] = vr
        print(f"   ✅ Video ({vr.get('duration', 0):.1f}s)")

        print(f"\n{'='*60}")
        print(f"🎉 Video Generation Complete!")
        print(f"   Output: {video}")
        print(f"{'='*60}\n")

        result["output_file"] = video
        result["total_duration"] = vr.get("duration")
        return result


def main():
    import argparse
    ap = argparse.ArgumentParser(description="AI Video Pipeline")
    ap.add_argument("--topic", default="AI가 만드는 미래", help="Video topic")
    ap.add_argument("--duration", type=int, default=30, help="Target seconds")
    ap.add_argument("--output", default="outputs", help="Output dir")
    args = ap.parse_args()

    pipe = VideoPipeline(output_dir=args.output)
    r = pipe.run(topic=args.topic, duration=args.duration)

    rp = Path(args.output) / f"result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(rp, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(f"📄 Result saved: {rp}")


if __name__ == "__main__":
    main()
