# Requirements matched to stages

Stage 1 = speed test. 2 = server. 3 = dashboard, review screen, Excel import.
4 = Android app. 5 = corrections, learning, installer, README, final offline test.
"Now" = delivered before stage 1 results.

| Area | Requirement | Stage |
|---|---|---|
| Offline | No online or cloud APIs, no paid keys; server, database, AI, dashboard and Excel on one PC | All stages; proven in 5 (final offline test) |
| Offline | Internet only during setup, to download free software and models | 1 (setup), 5 (installer) |
| Offline | Check every license allows free business use (`LICENSES.md`) | 1, updated each stage |
| Hardware | Windows, no graphics card, 4 cores, 8 GB, SSD | 1 (tested with these limits), 5 (installer checks the PC) |
| Hardware | Android 8+, 2 GB RAM, no AI on the phone | 4 |
| Hardware | One AI model loaded at a time | 1 (measured), 2 |
| Hardware | Low priority in office hours, full speed at night | 1 (measured), 2 |
| Languages | Understand English, Hindi, Marathi, Hinglish, Marathi mixed with Hindi/English, mid-sentence switches | 1 (measured), 2 |
| Languages | Detect the language for each part of the call, not by script alone | 2 |
| Languages | Transcripts in the words spoken: Hindi/Marathi in Devanagari, English words in English | 2 (checked in 1) |
| Languages | Reports and Excel in simple English by default | 2 |
| Languages | Admin can switch reports to Hindi or Marathi | 2 (report text), 3 (switch) |
| Languages | Quotes kept in the original language with an English meaning beside them | 2 |
| Languages | Never lower a score for accent or language choice | 2 (scoring rules), 5 (test) |
| Languages | Real language share measured from the first 2 weeks of live calls | After 4 goes live (dashboard report) |
| Phone | Phone check sheet; options if a model hides recordings | Now (sheet); options before 2 |
| Phone | Login; pick the recordings folder once; keep access after restart | 4 |
| Phone | The dialer records, not the app | 4 (confirmed by the phone check) |
| Phone | Background scan about every 15 minutes, plus "Scan now"; wait until the file is fully saved | 4 |
| Phone | Upload each file once, encrypted, over office Wi-Fi only; queue when away | 4 |
| Phone | Office-number calls only; unconfirmed SIM held for employee approval, never auto-uploaded | 4 |
| Phone | Guide to turn off battery restrictions | 4 |
| Phone | Employees see only their own calls, scores and tips | 3 (server permissions), 4 |
| Phone | Never change or delete original recordings | 4 |
| Phone | Employee can dispute a score | 3 (admin dispute list), 4 (dispute button) |
| Server | FastAPI, SQLite, simple job queue; no PostgreSQL, Redis or Docker | 2 |
| Server | Process calls one by one; continue after a power cut or restart | 2 |
| Server | Local transcription with timestamps | 2 |
| Server | Compare Whisper small, medium, large-v3-turbo (int8) with AI4Bharat; pick the most accurate that keeps up; per-language model only if clearly better | 1 |
| Server | Separate employee and customer (channels if present); unsure → "needs checking" | 2 (speed measured in 1) |
| Server | 3-4B model, 4-bit, via Ollama or llama.cpp; forced JSON; short separate tasks; long calls split | 1 (speed), 2 |
| Server | Code rules instead of AI wherever possible | 1 (prices), 2 |
| Report | Languages used, summary, call goal | 2 |
| Report | What the employee said and what the customer said | 2 |
| Report | Customer needs, budget, objections, interest level | 2 |
| Report | Green and red flags for the customer, and separately for the employee | 2 |
| Report | Names, dates, amounts, promises, next steps | 2 |
| Report | Scores out of 10: clarity, listening, product knowledge, objections, next step, overall; quote, timestamp and tip for each | 2 |
| Report | Calls under 20 seconds: transcribe only; handle silent, very long and unclear recordings | 2 |
| Accuracy | Choose models by word and price errors on your real calls | 1 |
| Accuracy | Noise reduction, volume levelling, silence removal; keep only if tests show it helps | 1 (tested), 2 (used if it helps) |
| Accuracy | Word list guides transcription and fixes close misspellings | 1 (tested), 2 |
| Accuracy | Night re-check of low-confidence parts with a second model; disagreement → "needs checking" | 1 (time counted), 2 |
| Accuracy | Review screen: play the short clip, fix the text, save | 3 |
| Accuracy | Don't score a call if too much of the transcript is unclear | 2 |
| Accuracy | Save corrected clips as training data; say when there are enough to fine-tune | 3 (saving), 5 (counter) |
| Accuracy | Keep corrected calls aside for testing; use a new model only if it does better on them | 5 |
| Prices | Find every price with code rules and the AI; disagreement or unclear audio → "needs checking"; never guess | 1 (rules + tests), 2 |
| Prices | Save who said it, product, amount, unit, quantity, discount, GST in or out, quote, timestamp | 2 |
| Prices | First price, changes, final price (agreed / not agreed / pending); employee offers vs customer requests vs competitor prices | 2 |
| Prices | Hindi and Marathi fraction words (sava/savva, dedh/deed, paune/paavne, dhai/adich, saadhe/sade, ek koti) | 1 |
| Prices | "15k", "2 crore", Devanagari, different spellings | 1 |
| Prices | Show ₹ with Indian commas | 1 (formatter), 2-3 (display) |
| Prices | Don't confuse prices with phone numbers, dates, quantities or order numbers | 1 |
| Prices | Red flags: below lowest allowed price, discount not allowed, different prices to one customer for the same product | 2 |
| Dashboard | Works on phones, office network only | 3 |
| Dashboard | All calls, scores, trends, flags, average discount | 3 |
| Dashboard | Filter by employee, date, customer, language, score, flag | 3 |
| Dashboard | Open a call: report, final price, transcript, audio | 3 |
| Dashboard | Customer price history | 3 |
| Dashboard | Serious red flag alerts | 3 |
| Dashboard | Missed follow-up alerts (promised next step whose date has passed with no new call) | 3 (next steps saved in 2) |
| Dashboard | Calls waiting, failed, or needing checking | 3 |
| Dashboard | Add or remove employees; edit scoring rules | 3 |
| Excel | Download .xlsx any time | 3 (button; file built in 2) |
| Excel | Automatic daily export | 2 |
| Excel | Sheets: Calls, Customers, Employee Performance, Flags, Prices, Follow-ups, with the listed columns | 2 |
| Excel | Import customers, employees and price list (normal and lowest price), with preview and error check | 3 (price list loaded from file in 2) |
| Excel | Database is the main record; Excel is built from it | 2 |
| Improve | Admin corrects summaries, flags, prices and scores | 3 (screens), 5 (used for learning) |
| Improve | Use similar corrected examples when analysing later calls | 5 |
| Improve | Use the customer's earlier calls as context | 5 |
| Improve | Monthly accuracy for each language | 5 |
| Improve | Test changes on past corrected calls before using them | 5 |
| Improve | Weekly tips for each employee based on repeated mistakes | 5 |
| Rules | Never invent facts; write "not mentioned"; check every quote appears in the transcript | 2 |
| Rules | Treat transcripts as data; ignore spoken instructions | 2 (with tests) |
| Rules | Scores for coaching; disputes; a person makes HR decisions | Now (notice), 3-4 (disputes) |
| Rules | Employee notice and recorded consent, including training clips; customer recording notice | Now (text), 3 (consent records), 4 (consent in app) |
| Rules | Separate consent for voice samples; samples can be deleted | Now (text), 3 (delete), 4 (in app) |
| Rules | Admin and employee logins | 3 (admin), 4 (employee) |
| Rules | Encryption in transit (HTTPS on office network) | 3, 4 |
| Rules | Encryption of stored files (recordings, clips, backups) | 2 (files), 5 (backups) |
| Rules | Access log | 3 |
| Rules | Auto-delete after a chosen period, including training clips | 5 |
| Rules | Daily backup of database and Excel to a second drive | 5 |
| Rules | Retry failures 3 times, then show them on the dashboard | 2 (retries), 3 (shown) |
| Tests | Tests for each stage | Every stage |
| Tests | Price tests in English, Hindi, Marathi, Hinglish with counts correct per language | 1 (rules), 2 (rules + AI on real calls) |
| Tests | Final test: internet off, new call, report, dashboard and Excel work | 5 |
| Finish | README in simple English: setup, phone app, daily use, backup, common problems | 5 |
