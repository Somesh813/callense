# How to prepare the real test calls (stage 1)

Read `docs/consent-notes.md` part 4 first. These files stay on this laptop.

## 1. Copy the recordings

Put each call in `D:\projects\Callense\testdata\real\`, named by its main language:

| Main language of the call | Name it |
|---|---|
| English | `english_1.m4a`, `english_2.m4a`, ... |
| Hindi | `hindi_1.m4a`, ... |
| Marathi | `marathi_1.m4a`, ... |
| Hinglish (Hindi + English) | `hinglish_1.m4a`, ... |
| Marathi mixed with Hindi or English | `marathimix_1.m4a`, ... |

Keep the file type the phone made (.m4a, .mp3, .amr, ...). 2 to 3 calls per
language. Calls of 2 to 10 minutes with some price talk are best.

## 2. Check the transcript

I will make a first draft for each call: `hindi_1.draft.txt`. The checker:

1. Opens the draft in Notepad and plays the call.
2. Fixes every word so it is **exactly what was said**:
   Hindi and Marathi words in Devanagari, English words in English letters.
3. If a number is already right (in digits or in words), leaves it as it is.
4. Writes `[unclear]` for words nobody can make out.
5. Saves it as `hindi_1.ref.txt` (File > Save As, Encoding: **UTF-8**).

## 3. List the prices

In the same folder, make `hindi_1.prices.txt` with one line for every price
said in the call: time, who said it, amount in rupees in digits.

```
01:36, employee, 101000
01:41, customer, 50
02:10, competitor, 45
```

Who: `employee`, `customer` or `competitor` (a price the customer heard elsewhere).
If no price was said, write `none`.

## 4. Tell me when it is done

The test programs read these files on this laptop and show me only numbers.
