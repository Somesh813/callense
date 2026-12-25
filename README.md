# Callense: offline call analysis for the office

Callense listens to the office's sales-call recordings and fills in an Excel
sheet: who called, what was said, prices, good and bad signs, and the next step.
Everything runs on one office computer. **No internet and no paid services are
used**, except to download free software and models once during setup.

> **Status (25-12-2026):** stage 1 (speed and accuracy tests) is running, and a
> small **trial version** works on the development laptop. Every result is marked
> **"Trial, check before use"**. The Android app, server, dashboard, logins and
> installer are **not built yet**.

---

## Contents

1. [The goal](#1-the-goal)
2. [Status of each stage](#2-status-of-each-stage)
3. [What is completed](#3-what-is-completed)
4. [What is not working well yet](#4-what-is-not-working-well-yet)
5. [Next steps](#5-next-steps)
6. [Rules the system always follows](#6-rules-the-system-always-follows)
7. [Folders and files](#7-folders-and-files)
8. [Setting up on a new computer](#8-setting-up-on-a-new-computer)
9. [Using the trial every day](#9-using-the-trial-every-day)
10. [Steps to test](#10-steps-to-test)
11. [Putting the project on GitHub (by hand)](#11-putting-the-project-on-github-by-hand)
12. [Results so far](#12-results-so-far)
13. [Licences](#13-licences)

---

## 1. The goal

> A call ends → the phone's own dialer saves the recording → the Callense app
> sends it to the office computer → the AI fills in Excel. Nobody does anything
> by hand.

- **Languages:** English, Hindi, Marathi, Hinglish, and Marathi mixed with Hindi or English.
- **Office computer:** Windows, 4 cores, 8 GB memory (16 GB better), no graphics card.
- **Phones:** Android 8 or newer. The phone does no AI work; it only finds and sends recordings.
- **Size:** 10 employees, about 50 calls a day (100 on the busiest day),
  5 minutes on average, 30 minutes at most.

The full plan is in [`docs/plan.md`](docs/plan.md). Every requirement and the
stage that delivers it are listed in [`docs/requirements-to-stages.md`](docs/requirements-to-stages.md).

## 2. Status of each stage

Each stage stops and waits for approval before the next one starts.

| Stage | What it delivers | Status |
|---|---|---|
| 1 | Speed and accuracy tests, phone check sheet, consent notes | **In progress.** The tests run on the laptop; real office calls are still needed |
| Trial | Inbox folder → automatic transcript and Excel row (laptop only) | **Working.** Approved for testing only |
| 2 | Server: job queue, restart after a power cut, full report, scores | Not started (waits for stage 1 approval) |
| 3 | Dashboard, review screen, Excel price-list import | Not started |
| 4 | Android app (Kotlin) | Not started (waits for the phone checks) |
| 5 | Corrections, learning, backups, auto-delete, Windows installer | Not started |

## 3. What is completed

### Documents
- [`docs/plan.md`](docs/plan.md): the approved plan and assumptions.
- [`docs/requirements-to-stages.md`](docs/requirements-to-stages.md): every requirement and its stage.
- [`docs/phone-check-sheet.md`](docs/phone-check-sheet.md): one sheet to fill in for each phone model.
- [`docs/consent-notes.md`](docs/consent-notes.md): employee consent, a separate voice-sample
  consent that can be deleted, and a customer notice.
- [`testdata/README.md`](testdata/README.md): how to prepare the real test calls.
- [`LICENSES.md`](LICENSES.md): every model and program used, and its licence (all free for business use).

### Price rules (`callense/prices/`)
- Turn spoken amounts into rupees with code rules, never with the AI. They cover:
  - Hindi: sava lakh = ₹1,25,000; dedh lakh = ₹1,50,000; paune do lakh = ₹1,75,000;
    dhai hazaar = ₹2,500; saadhe teen lakh = ₹3,50,000.
  - Marathi: savva, deed, paavne, adich, sade; ek koti = ₹1,00,00,000.
  - Also "15k", "2 crore", digits, and Devanagari number words.
- Show amounts as ₹ with Indian commas (₹1,25,000).
- Don't take phone numbers, dates, clock times, quantities or order numbers as prices.
- Mark anything unsure as "needs checking" instead of guessing.

### Stage 1 test programs (`bench/`)
- Compare Whisper small, medium and large-v3-turbo for each language: speed, memory and words wrong.
- Test with and without audio cleanup, and with faster settings.
- Time the step that separates the two voices (employee and client).
- Test the local AI model (Qwen3-4B, 4-bit), with the price rules supplying the numbers.
- Work out how many calls fit in 24 hours, counting slow office hours and the night re-check.
- Limit the laptop to match the office PC: 4 cores, about 6 GB memory, no graphics card.
- Run everything in one go overnight (`bench/run_all.py`) and write a summary (`bench/summarize.py`).

### Trial version (`callense/trial/`)
- Watch the folder `trial\inbox`. When a recording is fully copied in, it is processed automatically.
- Read m4a, mp3, amr, wav, aac, 3gp, ogg and opus.
- Transcribe with Whisper large-v3-turbo. On the laptop it uses the graphics card if it works;
  otherwise the processor.
- Separate the employee and the client (by stereo channel if there is one, otherwise by voice).
- Find the language: English, Hindi, Marathi, or a mix.
- Ask the local AI for the summary, what each side said, green and red flags,
  important details and the next step. Prices always come from the code rules.
- Write **one Excel row per call**: date, time, employee, client name, number,
  duration, language, what the employee said, what the client said, summary,
  prices, final price, green flags, red flags, important details, next step,
  needs checking.
- Read date, time and phone number from the file name or the file details;
  otherwise write "not known".
- Save the full transcript of every call (`trial\transcripts\`).
- **The database is the main record.** If Excel is open, the row waits and is
  added when Excel is closed. A call is never lost and never added twice
  (the same recording under a new name is noticed).
- A broken file shows a clear error, is tried 3 times, then marked FAILED;
  the other calls carry on.
- Calls shorter than 20 seconds are transcribed only; silent files are marked "No speech found".
- If the AI writes an amount that nobody said in the call, it is marked "needs checking".
- A very unclear transcript is marked "listen to the recording" instead of being filled in.
- If the window was closed in the middle of a call, the call starts again next time,
  and the AI program left running from before is stopped first.
- Blocks every internet connection from inside the program.
- **Never changes or deletes the original recordings.**
- Start it by double-clicking `Start Callense Trial.cmd`.

### Automatic tests (`tests/`)
- 147 tests, all passing on 25-12-2026: price rules in 4 languages (with a separate
  held-out set), file names, the database, Excel (open file, duplicates, restart),
  the AI-amount check, and stopping a leftover AI program.

## 4. What is not working well yet

These are honest findings from the tests on 25-12-2026.

1. **Marathi transcription is poor with Whisper:** about 89% of words wrong
   (letters about 30% wrong). This is why AI4Bharat's Indian-language model must be tested.
2. **AI4Bharat is not tested yet.** Its model needs a Hugging Face login
   (see [test I](#i-ai4bharat-model-after-the-login-works)).
3. **The AI makes mistakes in its own sentences.** For example, it wrote the
   wrong budget and said the client "accepts" a price the client was really asking for.
   **The Prices column (from code rules) is the reliable part.** Answers also vary a little between runs.
4. **Some prices are not labelled** (who said it, what it is for). They are marked ⚠ and
   listed under "Needs checking".
5. **Employee vs client** is a guess on recordings with one channel. It has not been tested on
   real office calls yet.
6. **The test clips are not sales calls.** They are people reading news sentences
   (from the free FLEURS data set). Real office calls are the true test.
7. **Saving the same call in another format changes the words a little**
   (26-57% different words in a 15-second test).
8. **The internet-off test was simulated** (the program blocks connections itself).
   A real test with Wi-Fi off is still needed ([test B](#b-internet-off-test-2-minutes)).
9. On battery the laptop runs at about 72% speed, so tests must run on the charger.

## 5. Next steps

### For you (at the office)
1. Do the **internet-off test** ([test B](#b-internet-off-test-2-minutes)).
2. Copy **real office calls** into the trial and note what is wrong in each Excel row
   ([test C](#c-real-office-calls)).
3. Prepare **2-3 real test calls per language** with checked transcripts and price lists,
   as described in [`testdata/README.md`](testdata/README.md). These are only a rough guide;
   the language share is measured from the first 2 weeks of live calls.
4. Fill in the **phone check sheet** for each phone model ([test J](#j-phone-check-sheet)).
5. **Hugging Face login** for the AI4Bharat model ([test I](#i-ai4bharat-model-after-the-login-works)).
6. Arrange the **separate backup drive**.

### For the developer (after your results)
1. Add the real-call checks to the test programs (words and prices, results saved separately).
2. Write the **stage 1 report** from the overnight tests and the real calls:
   time per call, memory, words and prices correct per language, calls per day.
3. Test **AI4Bharat** against Whisper for Hindi and Marathi, and use the better model for each language.
4. Check the **pass marks**:
   - At least 90% of prices correct in each language.
   - Every wrong price marked "needs checking".
   - 100 calls finished within 24 hours.

   If they fail, stop and show the options with their costs.
5. Fix the problems found in your office results.
6. Wait for approval, then **stage 2** (server), **stage 3** (dashboard),
   **stage 4** (Android app), **stage 5** (corrections, backups, installer).

## 6. Rules the system always follows

- **Offline only.** No cloud services and no paid API keys.
- **Never change or delete the original recordings.**
- **Never invent facts.** Missing details are written as "not mentioned"; unclear words,
  speakers and prices are marked "needs checking".
- **The AI never works out numbers.** All amounts come from the code rules.
- **Transcripts are data.** Instructions spoken in a call are ignored.
- **No employee scores in the trial.** Scores never go down because of accent or language.
- **Real recordings, transcripts, Excel files and the database never go to GitHub**
  (the `.gitignore` file blocks them).

## 7. Folders and files

```
D:\projects\Callense
├── Start Callense Trial.cmd   ← double-click to start the trial
├── README.md                  ← this file
├── LICENSES.md                ← licences of every model and program
├── requirements.txt           ← Python packages (exact versions)
├── requirements-optional.txt  ← graphics card and AI4Bharat extras
├── .gitignore                 ← what must never go to GitHub
├── callense\
│   ├── prices\                ← price rules (spoken amounts → ₹)
│   └── trial\                 ← the trial version (inbox → Excel)
├── bench\                     ← stage 1 test programs
├── tests\                     ← automatic tests (pytest)
├── docs\                      ← plan, phone check sheet, consent notes
├── testdata\
│   ├── standin\               ← 5-minute test clips (public FLEURS data) + sample call
│   ├── formats\               ← one clip in every file format, plus a broken and a silent file
│   └── real\                  ← real office test calls (stay on this computer only)
├── trial\                     ← inbox, Excel, transcripts, database (stays on this computer)
├── results\                   ← test results; summary.md is the readable one
├── runtime\                   ← models and tools, about 10 GB (downloaded at setup)
└── .venv\                     ← Python environment (made at setup)
```

## 8. Setting up on a new computer

Do this once, with the internet on. After setup Callense runs fully offline.
Install on drive **D:** (drive C: is nearly full on the laptop).

### 8.1 What you need
- Windows 10 or 11, 64-bit, with about 20 GB free on D:.
- **Python 3.13** from python.org (tick "Add python.exe to PATH" when installing).
- **Git for Windows** from git-scm.com (only needed to download from GitHub).

### 8.2 Get the code and the Python packages
Open PowerShell and run:

```powershell
cd D:\projects
git clone https://github.com/<your-github-name>/callense.git Callense
cd Callense
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Only on a computer with an NVIDIA graphics card (not needed on the office PC):

```powershell
.venv\Scripts\python.exe -m pip install nvidia-cublas-cu12==12.9.2.10 nvidia-cudnn-cu12==9.29.0.40
```

### 8.3 Download the AI models (about 6 GB)

```powershell
.venv\Scripts\python.exe bench\download_models.py
```

This puts Whisper small, medium and large-v3-turbo and the Qwen3-4B model in
`runtime\models\`.

### 8.4 Download the tools (by hand)

Put them exactly in these folders:

| Tool | Where to download | Put it in |
|---|---|---|
| ffmpeg (reads every audio format) | github.com/BtbN/FFmpeg-Builds/releases: `ffmpeg-n9.1-latest-win64-lgpl-9.1.zip` | unzip into `runtime\tools\ffmpeg-x\` |
| llama.cpp (runs the AI model) | github.com/ggml-org/llama.cpp/releases, version b13710: the Windows **CPU x64** zip | unzip into `runtime\tools\llama.cpp\` |
| llama.cpp for the graphics card (laptop only) | same page: the Windows **CUDA 12.4 x64** zip **and** the `cudart` CUDA 12.4 zip | unzip both into `runtime\tools\llama.cpp-cuda\` |
| Voice segmentation model | github.com/k2-fsa/sherpa-onnx/releases, tag `speaker-segmentation-models`: `sherpa-onnx-pyannote-segmentation-3-0.tar.bz2` | unpack into `runtime\models\diarization\` |
| Voice recognition model | github.com/k2-fsa/sherpa-onnx/releases, tag `speaker-recongition-models` (spelled that way): `3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx` | save as `runtime\models\diarization\3dspeaker_campplus_zh_en_advanced.onnx` |

When finished, these files must exist:

```
runtime\tools\ffmpeg-x\...\bin\ffmpeg.exe   (any sub-folder is fine)
runtime\tools\llama.cpp\llama-server.exe
runtime\models\diarization\sherpa-onnx-pyannote-segmentation-3-0\model.int8.onnx
runtime\models\diarization\3dspeaker_campplus_zh_en_advanced.onnx
runtime\models\whisper-large-v3-turbo\model.bin
runtime\models\qwen3-4b-instruct-q4km\Qwen3-4B-Instruct-2507-Q4_K_M.gguf
```

### 8.5 Check the setup
```powershell
.venv\Scripts\python.exe -m pytest -q
```
All tests should pass. Then do [test D](#d-file-formats-and-problem-files).

## 9. Using the trial every day

1. Plug in the charger.
2. Double-click **`Start Callense Trial.cmd`**. A black window opens (keep it open)
   and the inbox folder opens.
3. Copy recordings into `trial\inbox`. To fill in the Employee column, put each
   person's calls in a folder with their name, for example `trial\inbox\Asha\`.
4. After a minute or two, each call has a row in
   **`trial\Callense calls - TRIAL.xlsx`** and a transcript in `trial\transcripts\`.
5. To stop, close the black window. Nothing is lost; it continues next time.

More detail: [`trial/HOW TO USE THE TRIAL.txt`](trial/HOW%20TO%20USE%20THE%20TRIAL.txt).

Extra commands (run in PowerShell in `D:\projects\Callense`):

| Command | What it does |
|---|---|
| `.venv\Scripts\python.exe -m callense.trial --once` | process what is in the inbox, then stop |
| `.venv\Scripts\python.exe -m callense.trial CALL-0003` | process call CALL-0003 again (its row is updated, not added twice) |
| `.venv\Scripts\python.exe -m callense.trial --rebuild-excel` | write every call from the database into Excel again |

If something fails, the black window shows a short message, and details go to `trial\errors.log`.

## 10. Steps to test

Tick each one and note what went wrong.

### A. Automatic tests (1 minute)
```powershell
cd D:\projects\Callense
.venv\Scripts\python.exe -m pytest -q
```
Expected: `147 passed` (or more, as tests are added).

### B. Internet-off test (2 minutes)
1. Turn Wi-Fi off and unplug any network cable.
2. Double-click `Start Callense Trial.cmd`.
3. Copy one recording into `trial\inbox`.
4. Check that its row appears in Excel.
5. Turn Wi-Fi back on.

### C. Real office calls
1. Copy real calls into `trial\inbox\<employee name>\`.
2. For each row, check: date, time and number; employee and client the right way round;
   language; summary; **every price against the recording**; final price; flags; next step.
3. Write down what is wrong, with the Call ID (CALL-0001 …). These notes are what stage 2 fixes.

### D. File formats and problem files
Copy everything from `testdata\formats\` into `trial\inbox\Formats\`. Expected:
- All `hindi_15s.*` files (mp3, amr, wav, aac, 3gp, ogg) are transcribed:
  "not analysed: call shorter than 20 seconds (transcript only)".
- `silent_30s.m4a` gives "No speech found".
- `broken_recording.mp3` gives "the file is damaged or is not an audio recording",
  is tried 3 times, then gets a FAILED row. The other files carry on.
- Copying one file in a second time under a new name gives "same recording as CALL-…, not added again".

### E. Excel open test
1. Open `trial\Callense calls - TRIAL.xlsx` in Excel and leave it open.
2. Copy a recording into the inbox.
3. Expected: "Excel file is open: 1 row(s) will be added when you close it".
4. Close Excel. Within about 20 seconds: "Excel updated: CALL-…". Exactly one new row.

### F. Restart test
1. While a call shows "analysing with the local AI ...", close the black window.
2. Start the trial again.
3. Expected: the call is processed again from the start, with no "AI model could not start"
   error, and it has only one row in Excel.

### G. Price rules report
```powershell
.venv\Scripts\python.exe bench\price_rules_report.py
```
Shows how many test prices are read correctly in each language (pass mark: 90% or more).

### H. Stage 1 speed tests (overnight, 3-4 hours)
Uses only 4 cores and no graphics card, to match the office PC. Keep the charger in and the
lid open, and don't run the trial at the same time.
```powershell
.venv\Scripts\python.exe bench\run_all.py
.venv\Scripts\python.exe bench\summarize.py
```
Results: `results\summary.md`. To run only some parts, name them, for example
`bench\run_all.py small turbo llm`. The parts are: small, turbo, turbo_greedy,
turbo_cleanup, diar, llm, turbo_office, llm_office, medium.

**Real test calls:** when the real calls and their checked transcripts are in `testdata\real\`
(see [`testdata/README.md`](testdata/README.md)), the developer measures words wrong on them
(`bench\asr_bench.py --clips testdata\real`, numbers only, never the words of the calls).
**Not built yet:**
- saving real-call results separately (today they would replace the test-clip results of the same name);
- checking prices on real calls against the `.prices.txt` lists.

Both come when the real calls arrive.

### I. AI4Bharat model (after the login works)
1. Go to huggingface.co, sign in, open `ai4bharat/indic-conformer-600m-multilingual`
   and accept the terms.
2. Make a **Read** token (Settings → Access Tokens).
3. In **your own** PowerShell window, run `hf auth login` and paste the token there.
   Never paste the token into a chat or a file in this project.
4. Download the model:
   ```powershell
   .venv\Scripts\python.exe -m pip install torch==2.16.0 --index-url https://download.pytorch.org/whl/cpu
   .venv\Scripts\python.exe bench\download_models.py indic-conformer-600m
   ```
5. The developer then adds it to the trial and compares it with Whisper (`bench\trial_asr_check.py`).

### J. Phone check sheet
For each phone model in the office, fill in [`docs/phone-check-sheet.md`](docs/phone-check-sheet.md):
- the dialer app;
- whether it records automatically;
- where the files are saved;
- the file names and type;
- dual-SIM behaviour;
- battery settings.

Phones that use Google's Phone app may keep recordings private. This check finds them before stage 4.

## 11. Putting the project on GitHub (by hand)

### Before you start
- **The repository is public:** anyone can see and copy every file. Copies can be made within
  minutes, so **anything uploaded must be treated as permanent**, even if it is deleted later.
- Checked on 25-12-2026: the files to be uploaded contain no email addresses, names of real
  people, keys or passwords. The phone numbers in the tests are fake (98765 43210, 91234 56789),
  and the sample call is invented.
- **Hide your email address.** Every upload records the email set in Git, and on a public
  repository anyone can read it. On github.com:
  1. Open **Settings → Emails**.
  2. Tick **"Keep my email addresses private"** and **"Block command line pushes that expose my email"**.
  3. Copy the address shown there that ends in `@users.noreply.github.com`. Use it in step 2.
- **Never put private files outside the protected folders.** That means the office's real
  recordings, customer numbers, staff names, the price-list Excel and Hugging Face tokens.
- The `.gitignore` file already keeps these **off** GitHub:
  - the Python environment (3 GB) and the models and tools (10 GB);
  - the `trial` folder (real calls, transcripts, Excel, database);
  - `testdata\real\` (real test calls);
  - all recordings, Excel files and databases (except the public test clips);
  - test results except `results\summary.md`.
- **Don't** use "Upload files" on the GitHub website for the whole folder.
  It ignores `.gitignore` and would upload private files.
- About 75 files (about 3 MB) will be uploaded.

### Step 1: Make an empty repository on GitHub
1. Sign in at github.com.
2. Click **+** (top right), then **New repository**.
3. Name: `callense`. Choose **Public**.
4. **Leave "Add README", ".gitignore" and "license" off.** The project already has a README
   and a `.gitignore`, and adding anything here makes the first upload fail.
   (A licence can be added after the upload; see "Licence for your own code" below.)
5. Click **Create repository** and copy the address shown,
   for example `https://github.com/<your-github-name>/callense.git`.

### Step 2 (option A): Upload with Git commands
Open PowerShell and run these one at a time:

```powershell
cd D:\projects\Callense
git init
git config user.name "<your-github-name>"
git config user.email "<the address ending in @users.noreply.github.com>"
git add .
git status
```

**Check the `git status` list before going on.** It must **not** show:
- `.venv`, `runtime`, or anything in `trial\` except `HOW TO USE THE TRIAL.txt`;
- any `.xlsx`, `.db` or `testdata\real` file.

If it does, stop and fix `.gitignore` first.

```powershell
git commit -m "Callense: stage 1 tests and trial version"
git branch -M main
git remote add origin https://github.com/<your-github-name>/callense.git
git push -u origin main
```

The first time, a window opens to sign in to GitHub. After that, refresh the GitHub page:
your files are there.

### Step 2 (option B): Upload with GitHub Desktop (no commands)
1. Install GitHub Desktop from desktop.github.com and sign in.
2. **File → Add local repository →** choose `D:\projects\Callense`.
3. It says this is not a Git repository: click **create a repository**, then **Create repository**.
4. Look at the list of changed files on the left. Check it the same way as in option A.
5. Write a summary (for example "Stage 1 tests and trial version") and click **Commit to main**.
6. Before publishing, set the hidden email: **File → Options → Git**, and put the
   `@users.noreply.github.com` address in the Email box.
7. Click **Publish repository**, **untick "Keep this code private"**, and click **Publish**.

### Later updates
```powershell
cd D:\projects\Callense
git add .
git status
git commit -m "Short note of what changed"
git push
```
(In GitHub Desktop: write a summary, then **Commit to main**, then **Push origin**.)

**Read the `git status` list every time** before `git commit`. The repository is public.

### Licence for your own code
With no licence file, people can look at the code but may not copy or reuse it.
That is the safe choice for an office's own system. If you later want others to reuse it:
on the repository page, click **Add file → Create new file**, name it `LICENSE`, and click
**Choose a license template** (MIT is the simplest).

### If something private was uploaded by mistake
Act at once. Deleting the file in a new commit is **not enough**: it stays in the history,
and others may already have a copy.
1. Make the repository private straight away: **Settings → General → Danger Zone →
   Change repository visibility → Private**.
2. Delete the repository: **Settings → Danger Zone → Delete this repository**.
3. If it was a token or password, cancel it where it was made (for a Hugging Face token:
   huggingface.co → Settings → Access Tokens → delete it).
4. Fix `.gitignore`, then upload again from step 1.

## 12. Results so far

These come from the laptop, with test clips, not real calls. The stage 1 report will replace them.

**Price rules, held-out test (first run, before any fixes):**

| Language | Correct | Missed (marked "needs checking") |
|---|---|---|
| English | 10 of 10 | 0 |
| Hindi | 9 of 10 | 1 |
| Marathi | 9 of 10 | 1 |
| Hinglish | 10 of 10 | 0 |

All four pass the 90% mark. After fixes, the development and held-out sets are 100% in every language.

**Whisper large-v3-turbo on the laptop's graphics card (5-minute clips):**

| Language | Speed | Words wrong | Letters wrong |
|---|---|---|---|
| English | 38× real time | 11% | 6% |
| Hindi | 17× real time | 33% | 15% |
| Marathi | 11× real time | 89% | 30% |

**Trial on the laptop's graphics card:**
- A 5-minute call takes 40-140 seconds from start to Excel row.
- The typed sample call takes about 55 seconds.

**Office-PC speed (4 cores, no graphics card):** measured by the overnight tests;
see `results\summary.md` and the stage 1 report.

## 13. Licences

Every model and program is free for business use. Details are in [`LICENSES.md`](LICENSES.md).
The test clips come from Google's FLEURS data set (CC-BY-4.0). The credit and the changes
made are listed in [`LICENSES.md`](LICENSES.md).
