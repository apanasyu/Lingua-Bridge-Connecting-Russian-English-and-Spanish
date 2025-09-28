import os
import sys

try:
    import pyttsx3
except Exception as e:
    print("pyttsx3 not installed. pip install pyttsx3\n", e)
    sys.exit(1)

pref = os.getenv("LB_TTS_LANG_PREF", "es").lower()
engine = pyttsx3.init()
voices = engine.getProperty("voices")
print(f"Preference: {pref}")
for i, v in enumerate(voices):
    name = getattr(v, "name", "")
    idv = getattr(v, "id", "")
    langs = getattr(v, "languages", [])
    print(f"[{i}] {name}\n  id: {idv}\n  languages: {langs}")

