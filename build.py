#!/usr/bin/env python3
"""Builds the site's pages from template.html and lang/<code>.json.

python3 site/build.py          -> index.html (English) and <code>.html for every other language
python3 site/build.py --check  -> only checks the translations, prints SITE OK when they are complete
A translation is refused when a key is missing, empty, extra, or its HTML tags differ from English.
"""
import html, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The game's 33 languages, with their own names.
NAMES = {
    "en": "English", "fr": "Français", "de": "Deutsch", "es": "Español", "it": "Italiano", "pt": "Português",
    "nl": "Nederlands", "pl": "Polski", "cs": "Čeština", "sk": "Slovenčina", "sl": "Slovenščina", "hr": "Hrvatski",
    "hu": "Magyar", "ro": "Română", "bg": "Български", "el": "Ελληνικά", "ru": "Русский", "uk": "Українська",
    "lt": "Lietuvių", "lv": "Latviešu", "et": "Eesti", "fi": "Suomi", "sv": "Svenska", "da": "Dansk",
    "tr": "Türkçe", "ar": "العربية", "hi": "हिन्दी", "id": "Bahasa Indonesia", "vi": "Tiếng Việt",
    "ja": "日本語", "ko": "한국어", "zh-Hans": "简体中文", "zh-Hant": "繁體中文",
}
RTL = {"ar"}
# The trailer is dubbed in eleven languages; other pages play the English one.
# 720p60, ~1 Mbit/s, cut from trailer/out/trailer_<lang>.mp4 with:
#   ffmpeg -i trailer/out/trailer_de.mp4 -vf scale=1280:720:flags=lanczos -c:v libx264 \
#     -preset medium -crf 27 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart video/trailer_de.mp4
TRAILERS = {c: f"video/trailer_{c}.mp4" for c in ("de", "es", "fr", "hi", "it", "ja", "ko", "pt", "ru", "zh-Hans")}
TRAILERS["zh-Hant"] = "video/trailer_zh-Hans.mp4"  # Mandarin dub, same as the game's own fallback
DEFAULT_TRAILER = "video/trailer_en.mp4"
STEAM = "STEAM_URL"  # replace with the store page address once it exists
TAG = re.compile(r"</?[a-z]+>")


def page(code):
    return "index.html" if code == "en" else f"{code}.html"


def load(code):
    return json.loads((HERE / "lang" / f"{code}.json").read_text(encoding="utf-8"))


def problems(code, en):
    try:
        t = load(code)
    except (OSError, ValueError) as e:
        return [f"{code}: {e}"]
    out = [f"{code}: missing {k}" for k in en if not str(t.get(k, "")).strip()]
    out += [f"{code}: unknown key {k}" for k in t if k not in en]
    out += [f"{code}: tags differ in {k}" for k in en if k in t and sorted(TAG.findall(en[k])) != sorted(TAG.findall(str(t[k])))]
    return out


def build(code, present):
    t = load(code)
    options = "".join(
        f'<option value="{page(c)}"{" selected" if c == code else ""} lang="{c}">{n}</option>' for c, n in NAMES.items() if c in present)
    alternates = "\n".join(f'<link rel="alternate" hreflang="{c}" href="{page(c)}">' for c in present)
    # Only the English page (index.html) sends a first-time visitor to their browser's language.
    redirect = "" if code != "en" else """<script>
(function(){try{if(localStorage.getItem('lang'))return}catch(e){}
var have=%s;var ls=navigator.languages||[navigator.language||''];
for(var i=0;i<ls.length;i++){var l=ls[i].toLowerCase(),c=l.split('-')[0];
if(c==='zh'){c=/(tw|hk|mo|hant)/.test(l)?'zh-Hant':'zh-Hans'}
if(c==='en')return;if(have.indexOf(c)>=0){location.replace(c+'.html');return}}})();
document.querySelector('.nav select').addEventListener('change',function(e){try{localStorage.setItem('lang',e.target.selectedOptions[0].lang)}catch(x){}});
</script>""" % json.dumps([c for c in present if c != "en"])
    if code != "en":  # remember a manual choice made on any page
        redirect = """<script>document.querySelector('.nav select').addEventListener('change',function(e){try{localStorage.setItem('lang',e.target.selectedOptions[0].lang)}catch(x){}});</script>"""
    values = {**t, "lang": code, "dir": "rtl" if code in RTL else "ltr", "languages": options,
              "alternates": alternates, "redirect": redirect, "steam": STEAM,
              "trailer.file": TRAILERS.get(code, DEFAULT_TRAILER)}
    # Text in attributes (alt, meta) must not carry markup or quotes.
    attr = {"meta.description", "meta.og", "nav.language"} | {k for k in t if k.startswith(("alt.", "room."))}
    for k in attr & t.keys():
        values[k] = html.escape(TAG.sub("", t[k]), quote=True)
    out = re.sub(r"\{\{([a-zA-Z0-9_.]+)\}\}", lambda m: values[m.group(1)], (HERE / "template.html").read_text(encoding="utf-8"))
    (HERE / page(code)).write_text(out, encoding="utf-8")


def main():
    en = load("en")
    present = [c for c in NAMES if (HERE / "lang" / f"{c}.json").exists()]
    errs = [e for c in present for e in problems(c, en)]
    missing = [c for c in NAMES if c not in present]
    for e in errs:
        print(e)
    for c in missing:
        print(f"{c}: not translated yet")
    if "--check" in sys.argv:
        print("SITE OK" if not errs and not missing else "SITE INCOMPLETE")
        sys.exit(1 if errs or missing else 0)
    if errs:
        sys.exit(1)
    for c in present:
        build(c, present)
    print("built:", " ".join(page(c) for c in present))


if __name__ == "__main__":
    main()
