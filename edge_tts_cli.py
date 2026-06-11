#!/usr/bin/env python3
"""
Edge TTS 独立命令行工具
支持多语言文本转语音生成MP3文件，自动翻译

交互模式：直接运行 python edge_tts_cli.py
命令行模式：python edge_tts_cli.py "你好" -l ar
"""

import argparse
import asyncio
import sys
import io
from pathlib import Path

import edge_tts
import requests
from langdetect import detect, DetectorFactory, lang_detect_exception

DetectorFactory.seed = 0

# 脚本所在目录，用于存放输出文件
SCRIPT_DIR = Path(__file__).parent.resolve()

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


# Map langdetect codes (2-letter) to MyMemory locale codes
SRC_MAP = {
    "zh-cn": "zh-CN", "zh-tw": "zh-TW", "en": "en", "ja": "ja",
    "ko": "ko", "ar": "ar", "fr": "fr", "de": "de", "es": "es",
    "ru": "ru", "pt": "pt", "it": "it", "nl": "nl", "pl": "pl",
    "tr": "tr", "vi": "vi", "th": "th", "hi": "hi", "id": "id",
    "ms": "ms", "sv": "sv", "da": "da", "fi": "fi", "no": "nb",
    "cs": "cs", "hu": "hu", "ro": "ro", "uk": "uk", "el": "el",
    "he": "he", "bn": "bn", "ta": "ta", "te": "te", "mr": "mr",
    "gu": "gu", "kn": "kn", "ml": "ml", "si": "si", "ne": "ne",
}
# Map edge-tts locale codes to MyMemory target codes
TGT_MAP = {
    "zh-CN": "zh-CN", "zh-TW": "zh-TW", "zh-HK": "zh-HK",
    "ja-JP": "ja", "ko-KR": "ko",
}


def to_mymemory_code(locale):
    base = locale.split("-")[0].lower()
    if base == "nb":
        return "nb"
    return base


def translate_text(text, target_locale):
    target = TGT_MAP.get(target_locale, to_mymemory_code(target_locale))
    try:
        src = detect(text)
    except lang_detect_exception.LangDetectException:
        src = "en"
    source = SRC_MAP.get(src, src)

    r = requests.get(
        "https://api.mymemory.translated.net/get",
        params={"q": text, "langpair": f"{source}|{target}"},
        timeout=10,
    )
    data = r.json()
    if data.get("responseStatus") != 200:
        raise RuntimeError(data.get("responseDetails", "Unknown error"))
    return data["responseData"]["translatedText"]


async def list_languages():
    voices = await edge_tts.list_voices()
    languages = {}
    for voice in voices:
        lang = voice["Locale"]
        if lang not in languages:
            friendly = voice["FriendlyName"]
            if " - " in friendly:
                lang_name = friendly.split(" - ")[1]
            else:
                lang_name = lang
            languages[lang] = lang_name
    return languages


def resolve_language(input_code, languages):
    if input_code in languages:
        return input_code
    matches = [c for c in languages if c.startswith(input_code.upper()) or c.startswith(input_code)]
    if matches:
        return matches[0]
    matches = [c for c in languages if input_code in c.lower()]
    if matches:
        return matches[0]
    return None


async def list_voices_by_lang(language):
    voices = await edge_tts.list_voices()
    return [v for v in voices if v["Locale"] == language]


def get_output_path(filename):
    """返回脚本所在目录下的输出文件路径"""
    return SCRIPT_DIR / filename


async def generate_speech(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)


async def interactive():
    print("=" * 50)
    print("Edge TTS 语音生成工具（自动翻译）")
    print("=" * 50)
    print(f"输出目录: {SCRIPT_DIR}")

    languages = await list_languages()
    print("\n可用的语言:")
    codes = sorted(languages.keys())
    for i, code in enumerate(codes, 1):
        print(f"  {i:3}. {code:15} {languages[code]}")
    print(f"\n共 {len(codes)} 种语言")

    print("\n请输入语言编号或语言代码（例如输入 1 或 zh-CN）：")
    lang_input = input("> ").strip()

    if lang_input.isdigit():
        idx = int(lang_input) - 1
        if idx < 0 or idx >= len(codes):
            print(f"[FAIL] 无效编号: {lang_input}")
            sys.exit(1)
        language = codes[idx]
    else:
        language = resolve_language(lang_input, languages)
        if not language:
            print(f"[FAIL] 未找到语言: {lang_input}")
            print("请使用 --list-languages 查看可用的语言代码")
            sys.exit(1)

    print(f"\n已选择语言: {language} - {languages[language]}")

    voices = await list_voices_by_lang(language)
    if not voices:
        print(f"[FAIL] 语言 {language} 没有可用语音")
        sys.exit(1)

    print(f"\n可用的语音 ({language}):")
    for i, v in enumerate(voices, 1):
        print(f"  {i:3}. {v['ShortName']:40} ({v['Gender']})")

    print("\n请选择语音编号（回车选第1个）：")
    voice_input = input("> ").strip()

    if voice_input == "":
        voice = voices[0]["ShortName"]
    elif voice_input.isdigit():
        idx = int(voice_input) - 1
        if idx < 0 or idx >= len(voices):
            print(f"[FAIL] 无效编号: {voice_input}")
            sys.exit(1)
        voice = voices[idx]["ShortName"]
    else:
        voice = voice_input

    print(f"\n已选择语音: {voice}")

    print("\n请输入要转换的文本（任意语言）：")
    text = input("> ")

    print(f"\n正在翻译到 {languages[language]}...")
    try:
        translated = translate_text(text, language)
        print(f"翻译结果: {translated}")
    except Exception as e:
        print(f"[FAIL] 翻译失败: {e}")
        print("将使用原始文本")
        translated = text

    print("\n是否使用翻译后的文本生成语音？（回车确认，输入 n 使用原始文本）：")
    use_translated = input("> ").strip().lower()
    final_text = translated if use_translated != "n" else text

    default_output = f"output_{language}.mp3"
    print(f"\n输出文件名（回车默认 {default_output}）：")
    output = input("> ").strip()
    if not output:
        output = default_output

    output_path = get_output_path(output)

    print(f"\n正在生成语音...")
    print(f"原文: {text}")
    print(f"合成: {final_text}")
    print(f"语音: {voice}")
    print(f"输出: {output_path}")

    try:
        await generate_speech(final_text, voice, str(output_path))
        if output_path.exists():
            size_mb = output_path.stat().st_size / (1024 * 1024)
            print(f"\n[OK] 语音生成成功!")
            print(f"文件: {output_path}")
            print(f"大小: {size_mb:.2f} MB")
        else:
            print("[FAIL] 语音生成失败: 文件未创建")
            sys.exit(1)
    except Exception as e:
        print(f"[FAIL] 语音生成失败: {e}")
        sys.exit(1)


def main():
    if len(sys.argv) == 1:
        asyncio.run(interactive())
        return

    parser = argparse.ArgumentParser(
        description="Edge TTS 文本转语音（支持自动翻译）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s "你好" -l ar            # 中文→阿拉伯语音
  %(prog)s "Hello" -l zh-CN        # 英文→中文语音
  %(prog)s "你好，世界！"            # 中文语音（默认）
  %(prog)s "你好" --no-translate   # 不翻译，直接合成
  %(prog)s --list-languages
  %(prog)s --list-voices zh-CN
        """
    )

    parser.add_argument("text", nargs="?", help="要转换为语音的文本")
    parser.add_argument("-l", "--language", default="zh-CN", help="目标语言代码（默认：zh-CN）")
    parser.add_argument("-v", "--voice", help="具体语音（不指定时自动选择）")
    parser.add_argument("-o", "--output", default="output.mp3", help="输出文件名（默认：output.mp3）")
    parser.add_argument("--no-translate", action="store_true", help="不翻译，直接使用原文合成")
    parser.add_argument("--list-languages", action="store_true", help="列出所有可用语言")
    parser.add_argument("--list-voices", metavar="LANGUAGE", help="列出指定语言的所有可用语音")

    args = parser.parse_args()

    if args.list_languages:
        async def show_languages():
            languages = await list_languages()
            print("\n可用语言:")
            print("-" * 50)
            for code, name in sorted(languages.items()):
                print(f"{code:15} {name}")
            print(f"\n共 {len(languages)} 种语言")
        asyncio.run(show_languages())
        return

    if args.list_voices:
        async def show_voices():
            languages = await list_languages()
            lang = resolve_language(args.list_voices, languages)
            if not lang:
                print(f"[FAIL] 未找到语言: {args.list_voices}")
                sys.exit(1)
            voices = await list_voices_by_lang(lang)
            if not voices:
                print(f"[FAIL] 语言 {lang} 没有可用语音")
                sys.exit(1)
            print(f"\n{lang} ({languages.get(lang, '')}) 的可用语音:")
            print("-" * 60)
            for v in voices:
                print(f"{v['ShortName']:40} ({v['Gender']})")
            print(f"\n共 {len(voices)} 个语音")
        asyncio.run(show_voices())
        return

    if not args.text:
        parser.error("需要提供文本参数")

    async def do_generate():
        languages = await list_languages()
        lang = resolve_language(args.language, languages)
        if not lang:
            print(f"[FAIL] 未找到语言: {args.language}")
            sys.exit(1)
        language = lang

        voice = args.voice
        if not voice:
            voices = await list_voices_by_lang(language)
            if not voices:
                print(f"[FAIL] 语言 {language} 没有可用语音")
                sys.exit(1)
            voice = voices[0]["ShortName"]

        text = args.text
        if not args.no_translate:
            print(f"正在翻译到 {language}...")
            try:
                translated = translate_text(text, language)
                print(f"原文: {text}")
                print(f"译文: {translated}")
                text = translated
            except Exception as e:
                print(f"[FAIL] 翻译失败: {e}，使用原文")

        output_path = get_output_path(args.output)

        print(f"\n正在生成语音...")
        print(f"文本: {text}")
        print(f"语音: {voice}")
        print(f"输出: {output_path}")

        try:
            await generate_speech(text, voice, str(output_path))
            if output_path.exists():
                size_mb = output_path.stat().st_size / (1024 * 1024)
                print(f"\n[OK] 语音生成成功!")
                print(f"文件: {output_path}")
                print(f"大小: {size_mb:.2f} MB")
            else:
                print("[FAIL] 语音生成失败: 文件未创建")
                sys.exit(1)
        except Exception as e:
            print(f"[FAIL] 语音生成失败: {e}")
            sys.exit(1)

    asyncio.run(do_generate())


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n已取消")
        sys.exit(0)
    except Exception as e:
        print(f"[FAIL] 程序异常: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
