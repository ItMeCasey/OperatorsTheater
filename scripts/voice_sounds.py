"""Puts the finished voice clips into the mod: the sounds, sounds.json, the subtitles and the list VoiceList.java.

Usage: python scripts/voice_sounds.py [folder with <voice>/<line>_<n>.ogg, sound-review/ready when left out]
"""
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import voices

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "version-26.3/src/main/resources/assets/ot"
JAVA = ROOT / "common/src/main/java/com/itmecasey/ot/voice/VoiceList.java"
# picked by Casey; a voice that is not here is played as recorded
PITCH = {"ruth": .94, "dean": .94, "widow": .94, "conductor": .94}
# how far a line carries, in blocks
SHOUT, TALK, WHISPER, LOUDSPEAKER = 48, 24, 12, 64
# sounds without words: how many the voices of a group have of their own (sound-review/pain.py), and how many recordings of real people all of them share (sound-review/people.py: Freesound, CC0). Picked by Casey on 2026-12-25
CRIES = {"pain": (13, "groans"), "death": (9, "dies")}
CRYING = {"strays": (4, 3), "wardens": (4, 3), "crows": (0, 0)}
LOUD = {"shouting", "panicked", "furious"}
WHO = {"longstone": "Longstone", "rubezh": "Rubezh", "kuroshio": "Kuroshio", "strays": "Stray", "wardens": "Warden", "crows": "Crow", "foreman": "Foreman", "foreman_guards": "Foreman's Guard",
       "jack": "Jack Marlowe", "ruth": "Ruth Marlowe", "dean": "Dean Marlowe", "varga": "Colonel Varga", "sexton": "Sexton", "widow": "Widow", "powderman": "Powderman", "conductor": "Conductor"}


def seconds(file):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", file], capture_output=True, text=True, check=True).stdout)


def write(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")


def main():
    clips = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "sound-review/ready"
    all = [(role, f"{event.lower().replace(' ', '_')}_{i}", text, how) for role in voices.ROLES for event, i, text, _, how in voices.lines(role)]
    cries = [(role, f"{cry}_{i}", role if i <= own else "people", f"{cry}_{i if i <= own else i - own}", what) for role in voices.ROLES if voices.ROLES[role][1] in CRYING
             for (cry, (shared, what)), own in zip(CRIES.items(), CRYING[voices.ROLES[role][1]]) for i in range(1, own + shared + 1)]
    with ThreadPoolExecutor(8) as pool:
        cried = list(pool.map(lambda cry: seconds(clips / cry[2] / f"{cry[3]}.ogg"), cries))
        lengths = list(pool.map(lambda line: seconds(clips / line[0] / f"{line[1]}.ogg"), all))
    out = ASSETS / "sounds/voice"
    shutil.rmtree(out, ignore_errors=True)
    file = ASSETS / "sounds.json"
    sounds = {k: v for k, v in (json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}).items() if not k.startswith("voice.")}
    lang = ASSETS / "lang/en_us.json"
    words = {k: v for k, v in json.loads(lang.read_text(encoding="utf-8")).items() if not k.startswith("subtitles.ot.voice.")}
    listed = {}
    for (role, name, text, how), length in zip(all, lengths):
        (out / role).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(clips / role / f"{name}.ogg", out / role / f"{name}.ogg")
        reach = LOUDSPEAKER if role == "widow" else SHOUT if how in LOUD else WHISPER if how == "whispers" else TALK
        pitch = PITCH.get(role, 1)
        sound = {"name": f"ot:voice/{role}/{name}", "attenuation_distance": reach} | ({"pitch": pitch} if pitch != 1 else {})
        sounds[f"voice.{role}.{name}"] = {"subtitle": f"subtitles.ot.voice.{role}.{name}", "sounds": [sound]}
        words[f"subtitles.ot.voice.{role}.{name}"] = f"{WHO[voices.ROLES[role][1]]}: {text}"
        listed.setdefault(role, []).append(f"{name} {reach} {round(length / pitch * 20)}")
    for (role, name, folder, clip, what), length in zip(cries, cried):
        (out / folder).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(clips / folder / f"{clip}.ogg", out / folder / f"{clip}.ogg")
        subtitle = f"subtitles.ot.voice.{voices.ROLES[role][1]}.{name.split('_')[0]}"
        sounds[f"voice.{role}.{name}"] = {"subtitle": subtitle, "sounds": [{"name": f"ot:voice/{folder}/{clip}", "attenuation_distance": TALK}]}
        words[subtitle] = f"{WHO[voices.ROLES[role][1]]} {what}"
        listed[role].append(f"{name} {TALK} {round(length * 20)}")
    write(file, json.dumps(sounds, indent=2, ensure_ascii=False) + "\n")
    write(lang, json.dumps(dict(sorted(words.items())), indent=2, ensure_ascii=False) + "\n")
    rows = ",\n".join(f'        Map.entry("{role}", "{", ".join(names)}")' for role, names in listed.items())
    write(JAVA, f"""package com.itmecasey.ot.voice;

import java.util.Map;

/** Written by scripts/voice_sounds.py: what each voice can say, each line with how far it carries in blocks and how long it lasts in ticks. */
final class VoiceList {{
    static final Map<String, String> ALL = Map.ofEntries(
{rows});

    private VoiceList() {{
    }}
}}
""")
    print(len(all), "lines and", len(cries), "cries of", len(listed), "voices")


main()
