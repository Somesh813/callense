# Plan: Callense, offline call analysis for the office

## Assumptions (all kept in one settings file, easy to change)
- 10 employees, more can be added. Wrong? No design change.
- 50 calls a day, 100 on the busiest day. **Changes the design** above about 150 a day: smaller transcription model, or night re-check only for the worst parts.
- 5 minutes average, 30 minutes longest. Long calls are split into parts. **Changes capacity** if many calls run past 20 minutes.
- Mixed brands using the built-in dialer. **Biggest risk**: phones that use Google's Phone app keep recordings private, so those phones can't upload automatically. The phone check below finds this before stage 4.
- Office PC: 4 cores, 8 GB, no graphics card. **Changes the design** if it is older (no AVX2 support) or has less RAM: smaller models. With 16 GB I can allow longer call parts per AI task.
- Sales calls: enquiries, follow-ups, price negotiation. **Changes the scoring rules and AI tasks** if many calls are support or collections.
- Products come from your Excel price list. I need one sample file in stage 2 to map its columns.
- Equal language share until measured from the first 2 weeks of live calls (test calls can't show it). **Changes model choice** if Marathi is most calls (AI4Bharat may win there). Stage 1 capacity uses the slowest language, to be safe.
- Office number on a separate phone or a second SIM: both supported. If the SIM can't be confirmed, the call is held for approval and never uploaded automatically.
- Install on D:. Daily backup goes to the separate drive you arrange.

## Phone check (delivered: docs/phone-check-sheet.md, run during stage 1)
- One sheet per phone model: dialer app, recording folder, file names, file type, dual-SIM behaviour, battery settings.
- If a model hides its recordings, I show you the options and costs before stage 2.

## Delivered before stage 1 results
- Consent notes: docs/consent-notes.md (employee, separate voice-sample and training-clip consent with deletion, customer notice).
- Every requirement matched to a stage: docs/requirements-to-stages.md.

## How it is built (my calls, open to change)
- Server: Python FastAPI + SQLite on D:. A jobs table is the queue. Each step saves progress, so a power cut resumes where it stopped.
- One worker, one AI model in memory at a time. Office hours: low priority, 2 cores. Night: full speed.
- Audio cleanup (noise, volume, silence) is kept only if stage 1 shows it helps accuracy.
- Language per segment: audio language detection plus Hindi/Marathi marker words (है/नहीं vs आहे/नाही), not script.
- Speakers: separate channels if present. Otherwise light voice clustering, with each employee's voice enrolled once at setup. Unsure → "needs checking".
- Analysis model: 3-4B, 4-bit, via llama.cpp or Ollama, with forced JSON output. Candidates: Qwen3-4B, Phi-4-mini, Gemma 3 4B (licenses checked and recorded). The transcript is read once and reused across the short tasks.
- Prices: code rules (sava/savva, dedh/deed, paune/paavne, dhai/adich, saadhe/sade, k, lakh, crore, Devanagari) plus the AI, separately. If they disagree → "needs checking". Phone numbers, dates and quantities are filtered out by rules.
- Every quote is checked against the transcript. Spoken instructions are treated as data.
- Goal: a call ends, the phone's dialer saves the recording, the app sends it, the AI fills in Excel. Nobody does anything by hand.
- Dashboard: simple mobile-friendly pages, office network only, HTTPS. The database is the main record; Excel gets one row after every processed call (if Excel is open, the row waits and is added later, never twice).
- Android: Kotlin, Android 8+. The phone's own dialer records; the app only finds and sends recordings. It looks for a new recording as soon as a call ends, with the 15-minute scan as a backup. Folder access kept after restart, call log matched to find the SIM, encrypted upload on office Wi-Fi only.
- Test limits on this laptop: graphics card off, 4 cores, memory capped near 6 GB. This laptop is faster per core than a basic PC, so I add a safety margin and give you a script to re-run on the real office PC.

## Stages (I stop for your approval after each)
1. **Approved.** Speed test: Whisper small, medium and large-v3-turbo vs AI4Bharat, with and without audio cleanup. Report time per call, memory, word and price accuracy per language and calls per day. Includes price-rule tests in all 4 languages with correct counts.
   - Pass marks: at least 90% of prices correct in each language; every wrong price marked "needs checking"; 100 calls finished within 24 hours, including slower office hours and the night re-check.
   - If it fails: stop and show options with costs.
   - Results from 2-3 calls per language are only a rough guide.
   - **Trial version (approved tonight, on this laptop only):** an inbox folder; copy in a recording (m4a, mp3, amr, wav, aac, 3gp, ogg) and it is processed automatically. Output: transcript, employee/client split, summary, prices (code rules only for amounts), flags, details, next step, one Excel row per call marked "Trial, check before use". No scores. Graphics card used if it works; fully offline. Then the full stage 1 tests run overnight and I stop for your office results.
2. Server: one recording in, then transcript, report, prices, flags, scores and Excel out (built on the trial). Tests for restart recovery, short, silent and long calls, and quote checks.
3. Admin dashboard, review screen (play clip, fix text, save), Excel import with preview and error check, employees and scoring rules.
4. Android app, built after the phone checks: login, folder pick, auto upload, hold-for-approval, battery guide, own calls and tips, consent.
5. Corrections and learning, customer history, monthly accuracy, weekly tips, training-data counter with a held-out test set, backups, auto-delete, Windows installer that starts with the computer, README, final offline test.

## I will need later
- Stage 1: the test recordings and your word list. Stage 2: the price list Excel. Stage 5: the auto-delete period, office hours and office Wi-Fi name.
