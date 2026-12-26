"""Obsidian Edition Asset Pipeline for Rabbit's WinForge X (Windows 10 / 11 / 12)."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
from PIL import Image, ImageEnhance, ImageOps

REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"
CACHE_DIR = ASSETS_DIR / "ui_cache"

BUTTON_SIZES = {
    "sm": (132, 36),
    "md": (210, 42),
    "lg": (290, 50),
    "nav": (214, 42),
}

EMBLEMS = [
    "mascot",
    "health",
    "license",
    "debloat",
    "speed",
    "gaming",
    "security",
    "mods",
    "repair",
]


def _find_image(stem: str) -> Path | None:
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        p = ASSETS_DIR / f"{stem}{ext}"
        if p.exists():
            return p
    return None


def _ensure_fallback_rgb(size: tuple[int, int], color: tuple[int, int, int]) -> Image.Image:
    return Image.new("RGB", size, color)


def build_ico() -> None:
    src = _find_image("emblem_mascot")
    if src is None:
        img = _ensure_fallback_rgb((256, 256), (18, 22, 32)).convert("RGBA")
    else:
        img = Image.open(src).convert("RGBA")
        img = ImageOps.fit(img, (512, 512), method=Image.Resampling.LANCZOS)

    ico_path = ASSETS_DIR / "rabbit_icon.ico"
    img.save(
        ico_path,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print(f"[ASSETS] Built multi-size icon: {ico_path}")


def build_button_plates() -> None:
    for style in ("btn_primary", "btn_cyan", "btn_steel"):
        src = _find_image(style)
        base = Image.open(src).convert("RGBA") if src else _ensure_fallback_rgb((512, 128), (24, 30, 42)).convert("RGBA")
        # Save clean high-res master source plate for dynamic 3-slice auto-fit buttons at any DPI/width
        master = ImageOps.fit(base, (512, 128), method=Image.Resampling.LANCZOS)
        master.save(CACHE_DIR / f"{style}_src.png", format="PNG", optimize=True)
        for size_key, (w, h) in BUTTON_SIZES.items():
            normal = ImageOps.fit(base, (w, h), method=Image.Resampling.LANCZOS)
            hover = ImageEnhance.Brightness(normal).enhance(1.22)
            hover = ImageEnhance.Contrast(hover).enhance(1.08)
            normal.save(CACHE_DIR / f"{style}_{size_key}.png", format="PNG", optimize=True)
            hover.save(CACHE_DIR / f"{style}_{size_key}_hover.png", format="PNG", optimize=True)
    print("[ASSETS] Built 3-slice master plates + pre-sized button plates (sm/md/lg/nav + hover glow).")


def build_emblems() -> None:
    for key in EMBLEMS:
        src = _find_image(f"emblem_{key}")
        base = Image.open(src).convert("RGBA") if src else _ensure_fallback_rgb((256, 256), (20, 26, 36)).convert("RGBA")
        for px in (24, 28, 48, 56, 64, 96):
            resized = ImageOps.fit(base, (px, px), method=Image.Resampling.LANCZOS)
            resized.save(CACHE_DIR / f"emblem_{key}_{px}.png", format="PNG", optimize=True)
    print(f"[ASSETS] Built {len(EMBLEMS)} section & mascot emblems.")


def build_surfaces() -> None:
    hero_src = _find_image("hero_studio")
    hero_img = Image.open(hero_src).convert("RGB") if hero_src else _ensure_fallback_rgb((1280, 720), (11, 13, 17))
    ImageOps.fit(hero_img, (1280, 720), method=Image.Resampling.LANCZOS).save(
        CACHE_DIR / "hero_setup.png", format="PNG", optimize=True
    )

    hw, hh = hero_img.size
    hero_slice = hero_img.crop((0, int(hh * 0.04), hw, int(hh * 0.78)))
    target_h = 128
    target_w = max(240, int(hero_slice.width * (target_h / max(1, hero_slice.height))))
    hero_slice.resize((target_w, target_h), Image.Resampling.LANCZOS).save(
        CACHE_DIR / "hero_header_center.png", format="PNG", optimize=True
    )

    hdr_src = _find_image("header_bar")
    hdr_img = Image.open(hdr_src).convert("RGB") if hdr_src else _ensure_fallback_rgb((1280, 128), (14, 17, 23))
    ImageOps.fit(hdr_img, (1280, 128), method=Image.Resampling.LANCZOS).save(
        CACHE_DIR / "header_bar.png", format="PNG", optimize=True
    )

    ban_src = _find_image("banner_section")
    ban_img = Image.open(ban_src).convert("RGB") if ban_src else _ensure_fallback_rgb((1020, 88), (20, 26, 36))
    ImageOps.fit(ban_img, (1020, 88), method=Image.Resampling.LANCZOS).save(
        CACHE_DIR / "banner_section.png", format="PNG", optimize=True
    )
    print("[ASSETS] Built hero, header, and section banner surfaces.")




def build_installer_bmps() -> None:
    """Build 24-bit RGB BMP wizard artwork for the Inno Setup Windows 10/11/12 installer."""
    hero_src = _find_image("hero_studio")
    mascot_src = _find_image("emblem_mascot")

    # 164x314 vertical sidebar banner from the center of the 2K Skull-Rabbit studio hero
    if hero_src:
        himg = Image.open(hero_src).convert("RGB")
        hw, hh = himg.size
        # Focus cleanly on the centered Skull-Rabbit portrait
        crop_w = int(hh * (164 / 314))
        left = max(0, (hw - crop_w) // 2)
        sidebar = himg.crop((left, 0, min(hw, left + crop_w), hh)).resize((164, 314), Image.Resampling.LANCZOS)
    else:
        sidebar = _ensure_fallback_rgb((164, 314), (11, 13, 17))
    sidebar.save(CACHE_DIR / "wizard_sidebar.bmp", format="BMP")

    # 55x58 top-right header medallion for every wizard step page
    if mascot_src:
        mimg = Image.open(mascot_src).convert("RGB")
        small = ImageOps.fit(mimg, (55, 58), method=Image.Resampling.LANCZOS)
    else:
        small = _ensure_fallback_rgb((55, 58), (18, 22, 32))
    small.save(CACHE_DIR / "wizard_small.bmp", format="BMP")
    print("[ASSETS] Built Inno Setup wizard BMP artwork (164x314 sidebar + 55x58 header badge).")


def build_audio() -> None:
    target_wav = ASSETS_DIR / "menu_music.wav"
    candidates: list[Path] = []
    for ext in ("*.mp3", "*.wav", "*.flac", "*.ogg", "*.m4a"):
        for p in sorted(ASSETS_DIR.glob(ext)):
            if p.name.lower() == "menu_music.wav":
                continue
            candidates.append(p)

    if not candidates:
        print("[ASSETS] No custom soundtrack found in assets/ - skipping menu_music.wav bake.")
        return

    src_audio = candidates[0]
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print(f"[ASSETS] WARNING: FFmpeg not found on PATH; cannot bake {src_audio.name}.")
        return

    cmd = [
        ffmpeg, "-y", "-i", str(src_audio),
        "-filter:a", "volume=0.50",
        "-acodec", "pcm_s16le", "-ar", "44100", "-ac", "2",
        str(target_wav),
    ]
    print(f"[ASSETS] Baking soundtrack at 50% volume: {src_audio.name} -> menu_music.wav")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"[ASSETS] FFmpeg failed: {proc.stderr[-500:]}")
        sys.exit(1)
    size_mb = target_wav.stat().st_size / (1024 * 1024)
    print(f"[ASSETS] Baked {target_wav.name} ({size_mb:.2f} MB)")


def main() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    build_ico()
    build_button_plates()
    build_emblems()
    build_surfaces()
    build_installer_bmps()
    build_audio()
    print("[ASSETS] Rabbit's WinForge X (Obsidian Edition) asset pipeline complete.")


if __name__ == "__main__":
    main()
