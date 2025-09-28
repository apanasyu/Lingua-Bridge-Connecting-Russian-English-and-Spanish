Lingua Bridge: Español

Short Description

Lingua Bridge: Español is an interactive language-learning game designed for Russian and English speakers who want to learn Spanish. Players progress through a structured curriculum of the top 500 most common Spanish words, divided into stages. Each stage combines vocabulary, pronunciation, and context practice with fun mini-games. Learners can take as much time as they need in each stage, mastering the basics before unlocking the next level.

Features

- 12 stages covering ~500 high-frequency words
- Tri‑language view per word: Spanish, English, Russian
- Pronunciation helpers: Spanish pronunciation + Russian phonetic spelling; optional IPA field
- Mini‑games: Flash Match, Pronounce It, Word Builder, Quick Choice, Sentence Puzzle (scaffolded)
- Review mode with spaced repetition across stages
- Audio hooks for Spanish voice/TTS (local/offline friendly)
- UI language chooser: English or Russian
- Progress tracking per stage and overall

Repository Structure

- `README.md`: This guide
- `requirements.txt`: Python dependencies for the local app
- `spanish_top_500_rufix_v3.csv`: Source data with 500 words (already included)
- `src/`
  - `app/`
    - `streamlit_app.py`: Main app (Streamlit)
    - `config.py`: App configuration and constants
  - `core/`
    - `models.py`: Typed models for words, stages, progress
    - `curriculum.py`: CSV loader and stage bucketing (12 stages)
    - `scheduler.py`: Simple spaced‑repetition scheduler + persistence
  - `games/`
    - `flash_match.py`: Flash Match mini‑game (implemented minimal MVP)
    - `pronounce_it.py`: Pronounce It (placeholder)
    - `word_builder.py`: Word Builder (placeholder)
    - `quick_choice.py`: Quick Choice (placeholder)
    - `sentence_puzzle.py`: Sentence Puzzle (placeholder)
  - `i18n/`
    - `strings_en.json`: English UI strings
    - `strings_ru.json`: Russian UI strings
  - `llm/`
    - `ollama_client.py`: Optional integration with local Ollama (e.g., GPT‑OSS) for sentence generation/evaluation
  - `storage/`
    - `progress.json`: Created at runtime for user progress (git‑ignored)

Data Format

The provided CSV is expected to have columns like:

- `Rank`: 1..500
- `Spanish`: Word in Spanish
- `Pronunciation`: Spanish pronunciation helper (plain phonetic)
- `English`: English translation
- `RussianPronunciation`: Russian‑style phonetic spelling
- `RussianTranslation`: Russian translation

Note: IPA may be added later as an optional column `IPA`. The loader tolerates its absence.

Stages and Review

- 12 stages are created by bucketing by rank, ~40–50 words per stage.
- Review mode surfaces previously learned words by spaced‑repetition: words reappear based on correctness history.
- Learners may stay in any stage as long as they need; no time gating.

Mini‑Games (Design)

- Flash Match: Match Spanish → Russian → English (MVP included).
- Pronounce It: Play audio; user types what they hear (TTS hooks prepared).
- Word Builder: Fill missing letters in Spanish word.
- Quick Choice: Timed multiple choice on translations.
- Sentence Puzzle: Arrange words into a correct Spanish sentence.

Audio

- Every word/sentence can have audio. The app exposes hooks to play audio files if present or synthesize TTS using local engines.
- You can generate audio offline using your preferred TTS and drop files into an `assets/audio/` folder; filenames should match the Spanish word or a stable ID.

Ollama / GPT‑OSS (Optional)

- The repo includes a thin client for Ollama to generate example sentences, explanations, or to validate free‑text answers locally with an LLM (no cloud).
- Configure the model in `src/llm/ollama_client.py`. Example: `gpt-oss:120b`.

Quick Start

1) Prerequisites

- Python 3.10+
- Local environment capable of running Streamlit
- Optional: Ollama installed locally for LLM features

2) Install deps

- Create/activate a virtual environment
- Install requirements:

  pip install -r requirements.txt

3) Run the app

  streamlit run src/app/streamlit_app.py

4) Data path

- The app looks for `spanish_top_500_rufix_v3.csv` in the project root. Alternatively, set `LB_DATA_CSV` env var to a custom path.

5) Next steps

- Add audio files to `assets/audio/` (matching words) or connect a local TTS.
- Expand the mini‑games, add timing, streaks, badges.
- Add IPA column and enrich pronunciations.

Configuration

- `LB_UI_LANG`: `en` or `ru` (default `en`).
- `LB_DATA_CSV`: Absolute or relative path to the CSV.
- `LB_MODEL_NAME`: Ollama model name (e.g., `gpt-oss:120b`).

Progress Storage

- User progress is saved to `src/storage/progress.json` automatically. Delete the file to reset progress.

Roadmap

- Implement remaining mini‑games with polished UX.
- Add audio pack generation script (batch TTS with caching).
- Improve scheduler (Leitner/SM2 options).
- Offline IPA generation/import pipeline.
- Export/import user progress.

How to Play: Flash Match

- Goal: pick the correct Russian and English translations for the shown Spanish word.
- You’ll see a Spanish word at the top; use the pronunciation hint when available.
- Choose its Russian translation and English translation from the options.
- Click “Check” to get feedback. Correct/incorrect attempts update your progress and drive review scheduling so tricky words resurface later.
