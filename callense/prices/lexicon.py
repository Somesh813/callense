"""Word lists for spoken numbers and price words in English, Hindi and Marathi.

Devanagari words are matched after `norm_dev`, romanized words after
`latin_key`, so common spelling differences (हज़ार/हजार, pachchis/pachees,
savva/sawa) land on the same key.
"""
from __future__ import annotations

import re
import unicodedata

# ---------------------------------------------------------------- normalizing

_HALF_NASAL = re.compile("[\u0919\u091e\u0923\u0928\u092e]\u094d(?=[\u0915-\u0939])")


def norm_dev(word: str) -> str:
    """Normalize a Devanagari word: drop nukta and joiners, unify nasal marks."""
    w = unicodedata.normalize("NFC", word)
    w = w.replace("\u093c", "").replace("\u200c", "").replace("\u200d", "")
    w = w.replace("\u0901", "\u0902")  # chandrabindu -> anusvara
    w = w.replace("\u0931", "\u0930")  # eyelash ra -> ra
    w = _HALF_NASAL.sub("\u0902", w)  # पन्द्रह -> पंद्रह
    return w


def latin_key(word: str) -> str:
    """Spelling-tolerant key for romanized words (hazaar/hazar/hajar -> hajar)."""
    w = word.lower()
    w = w.replace("chch", "ch").replace("chh", "ch")
    w = w.replace("ee", "i").replace("oo", "u").replace("aa", "a")
    w = w.replace("w", "v").replace("z", "j").replace("ph", "f")
    w = re.sub(r"(.)\1+", r"\1", w)
    w = re.sub(r"([aeiou])h$", r"\1", w)
    return w


# ---------------------------------------------------------------- numbers 1-99

HINDI_DEV = {
    1: "एक", 2: "दो", 3: "तीन", 4: "चार", 5: "पाँच पांच", 6: "छह छः छे छै",
    7: "सात", 8: "आठ", 9: "नौ", 10: "दस", 11: "ग्यारह", 12: "बारह", 13: "तेरह",
    14: "चौदह", 15: "पंद्रह पन्द्रह", 16: "सोलह", 17: "सत्रह", 18: "अठारह अट्ठारह",
    19: "उन्नीस", 20: "बीस", 21: "इक्कीस", 22: "बाईस", 23: "तेईस तेइस", 24: "चौबीस",
    25: "पच्चीस", 26: "छब्बीस", 27: "सत्ताईस सत्ताइस", 28: "अट्ठाईस अठ्ठाईस अठाईस",
    29: "उनतीस उन्तीस", 30: "तीस", 31: "इकतीस इकत्तीस", 32: "बत्तीस", 33: "तैंतीस तेंतीस",
    34: "चौंतीस चौतीस", 35: "पैंतीस पैतीस", 36: "छत्तीस", 37: "सैंतीस", 38: "अड़तीस",
    39: "उनतालीस उनचालीस", 40: "चालीस", 41: "इकतालीस", 42: "बयालीस बियालीस",
    43: "तैंतालीस तेंतालीस", 44: "चवालीस चौवालीस चव्वालीस", 45: "पैंतालीस",
    46: "छियालीस", 47: "सैंतालीस", 48: "अड़तालीस", 49: "उनचास उनपचास", 50: "पचास",
    51: "इक्यावन", 52: "बावन", 53: "तिरपन तिरेपन", 54: "चौवन चव्वन", 55: "पचपन",
    56: "छप्पन", 57: "सत्तावन", 58: "अट्ठावन अठावन", 59: "उनसठ", 60: "साठ",
    61: "इकसठ", 62: "बासठ", 63: "तिरसठ तिरेसठ", 64: "चौंसठ चौसठ", 65: "पैंसठ",
    66: "छियासठ", 67: "सड़सठ सरसठ", 68: "अड़सठ", 69: "उनहत्तर", 70: "सत्तर",
    71: "इकहत्तर", 72: "बहत्तर", 73: "तिहत्तर", 74: "चौहत्तर", 75: "पचहत्तर",
    76: "छिहत्तर", 77: "सतहत्तर", 78: "अठहत्तर", 79: "उन्यासी उनासी", 80: "अस्सी",
    81: "इक्यासी", 82: "बयासी", 83: "तिरासी", 84: "चौरासी", 85: "पचासी",
    86: "छियासी", 87: "सत्तासी", 88: "अट्ठासी", 89: "नवासी", 90: "नब्बे",
    91: "इक्यानवे", 92: "बानवे", 93: "तिरानवे", 94: "चौरानवे", 95: "पचानवे पंचानवे",
    96: "छियानवे", 97: "सत्तानवे", 98: "अट्ठानवे", 99: "निन्यानवे निन्यानबे",
}

MARATHI_DEV = {
    1: "एक", 2: "दोन", 3: "तीन", 4: "चार", 5: "पाच", 6: "सहा", 7: "सात", 8: "आठ",
    9: "नऊ", 10: "दहा", 11: "अकरा", 12: "बारा", 13: "तेरा", 14: "चौदा", 15: "पंधरा",
    16: "सोळा", 17: "सतरा", 18: "अठरा", 19: "एकोणीस एकोणिस", 20: "वीस", 21: "एकवीस",
    22: "बावीस", 23: "तेवीस", 24: "चोवीस चौवीस", 25: "पंचवीस", 26: "सव्वीस",
    27: "सत्तावीस", 28: "अठ्ठावीस अठ्ठाविस", 29: "एकोणतीस", 30: "तीस", 31: "एकतीस",
    32: "बत्तीस", 33: "तेहतीस", 34: "चौतीस", 35: "पस्तीस", 36: "छत्तीस", 37: "सदतीस",
    38: "अडतीस", 39: "एकोणचाळीस", 40: "चाळीस", 41: "एक्केचाळीस", 42: "बेचाळीस",
    43: "त्रेचाळीस", 44: "चव्वेचाळीस", 45: "पंचेचाळीस", 46: "सेहेचाळीस शेहेचाळीस",
    47: "सत्तेचाळीस", 48: "अठ्ठेचाळीस", 49: "एकोणपन्नास", 50: "पन्नास",
    51: "एक्कावन्न एक्कावन", 52: "बावन्न", 53: "त्रेपन्न", 54: "चोपन्न",
    55: "पंचावन्न", 56: "छप्पन्न", 57: "सत्तावन्न", 58: "अठ्ठावन्न", 59: "एकोणसाठ",
    60: "साठ", 61: "एकसष्ठ", 62: "बासष्ठ", 63: "त्रेसष्ठ", 64: "चौसष्ठ", 65: "पासष्ठ",
    66: "सहासष्ठ", 67: "सदुसष्ठ", 68: "अडुसष्ठ", 69: "एकोणसत्तर", 70: "सत्तर",
    71: "एकाहत्तर", 72: "बाहत्तर", 73: "त्र्याहत्तर", 74: "चौऱ्याहत्तर",
    75: "पंच्याहत्तर", 76: "शहात्तर", 77: "सत्याहत्तर", 78: "अठ्ठ्याहत्तर",
    79: "एकोणऐंशी", 80: "ऐंशी", 81: "एक्क्याऐंशी", 82: "ब्याऐंशी", 83: "त्र्याऐंशी",
    84: "चौऱ्याऐंशी", 85: "पंच्याऐंशी", 86: "शहाऐंशी", 87: "सत्त्याऐंशी",
    88: "अठ्ठ्याऐंशी", 89: "एकोणनव्वद", 90: "नव्वद", 91: "एक्क्याण्णव",
    92: "ब्याण्णव", 93: "त्र्याण्णव", 94: "चौऱ्याण्णव", 95: "पंच्याण्णव",
    96: "शहाण्णव", 97: "सत्त्याण्णव", 98: "अठ्ठ्याण्णव", 99: "नव्व्याण्णव",
}

HINDI_LATIN = {
    1: "ek", 2: "do", 3: "teen tin", 4: "char chaar", 5: "paanch panch",
    6: "chhe chhah che chheh", 7: "saat sat", 8: "aath ath", 9: "nau", 10: "das dus",
    11: "gyarah gyara", 12: "barah bara", 13: "terah tera", 14: "chaudah chauda",
    15: "pandrah pandra", 16: "solah sola", 17: "satrah satra", 18: "atharah athara",
    19: "unnis unees unnees", 20: "bees bis", 21: "ikkis ikkees", 22: "bais baees baais",
    23: "teis teyis", 24: "chaubis chaubees chobis", 25: "pachchis pachis pachees pachhis",
    26: "chhabbis chabbis chhabbees", 27: "sattais sattaees", 28: "atthais athais atthaees",
    29: "untis untees unatees", 30: "tees tis", 31: "iktis ikattis iktees",
    32: "battis battees", 33: "taintis taitees tentees", 34: "chauntis chautees",
    35: "paintis paitees pentees", 36: "chhattis chattis chhattees", 37: "saintis saitees",
    38: "adtis artees adtees", 39: "untalis unchalees", 40: "chalis chaalis chalees",
    41: "iktalis iktalees", 42: "bayalis byalis bayalees", 43: "taintalis taitalees",
    44: "chavalis chauvalis chawalees", 45: "paintalis pentalis paitalees",
    46: "chhiyalis chiyalis", 47: "saintalis saitalees", 48: "adtalis artalis adtalees",
    49: "unchas", 50: "pachas pachaas", 51: "ikyavan ikyawan", 52: "bavan baawan",
    53: "tirpan tirepan", 54: "chauvan chauwan", 55: "pachpan", 56: "chhappan chappan",
    57: "sattavan sattawan", 58: "atthavan athawan", 59: "unsath unsaath", 60: "saath sath",
    61: "iksath iksaath", 62: "basath baasath", 63: "tirsath tiresath",
    64: "chaunsath chausath", 65: "painsath pensath", 66: "chhiyasath chiyasath",
    67: "sadsath sarsath", 68: "adsath arsath", 69: "unhattar", 70: "sattar",
    71: "ikhattar", 72: "bahattar", 73: "tihattar", 74: "chauhattar",
    75: "pachhattar pachattar", 76: "chhihattar", 77: "sathattar satattar",
    78: "athhattar athattar", 79: "unyasi unasi", 80: "assi assee", 81: "ikyasi",
    82: "bayasi", 83: "tirasi", 84: "chaurasi", 85: "pachasi", 86: "chhiyasi",
    87: "sattasi", 88: "atthasi", 89: "navasi nawasi", 90: "nabbe", 91: "ikyanve",
    92: "banve", 93: "tiranve", 94: "chauranve", 95: "pachanve", 96: "chhiyanve",
    97: "sattanve", 98: "atthanve", 99: "ninyanve ninyanbe",
}

MARATHI_LATIN = {
    1: "ek", 2: "don", 3: "teen tin", 4: "char", 5: "pach paach", 6: "saha",
    7: "saat sat", 8: "aath", 9: "nau nav", 10: "daha", 11: "akra", 12: "bara baara",
    13: "tera", 14: "chauda", 15: "pandhra pandhara", 16: "sola", 17: "satra",
    18: "athra athara", 19: "ekonis", 20: "vees vis", 21: "ekvis", 22: "bavis",
    23: "tevis", 24: "chovis", 25: "panchvis pachvis", 26: "savvis", 27: "sattavis",
    28: "aththavis", 29: "ekontis", 30: "tees tis", 40: "chalis chaalis",
    50: "pannas pannaas", 60: "saath sath", 70: "sattar", 80: "ainshi aenshi",
    90: "navvad navad",
}

ENGLISH = {
    1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven",
    8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen",
    14: "fourteen", 15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen",
    19: "nineteen", 20: "twenty", 30: "thirty", 40: "forty", 50: "fifty",
    60: "sixty", 70: "seventy", 80: "eighty", 90: "ninety",
}
ENGLISH_TENS = {latin_key(ENGLISH[v]) for v in (20, 30, 40, 50, 60, 70, 80, 90)}

# ---------------------------------------------------------------- other words

SCALES_DEV = {"सौ": 100, "शंभर": 100, "हजार": 1000, "लाख": 100000,
              "करोड": 10**7, "कोटी": 10**7, "कोटि": 10**7}
SCALES_LATIN = {
    "hundred": 100, "hundreds": 100, "sau": 100, "shambhar": 100, "shambar": 100,
    "thousand": 1000, "thousands": 1000, "hazaar": 1000, "hazar": 1000,
    "hajar": 1000, "hajaar": 1000,
    "lakh": 100000, "lakhs": 100000, "lac": 100000, "lacs": 100000, "laakh": 100000,
    "million": 10**6,
    "crore": 10**7, "crores": 10**7, "cr": 10**7, "karod": 10**7, "karor": 10**7,
    "koti": 10**7,
}
# Marathi case endings that can follow a scale word: लाखात, हजाराला, कोटीत ...
SCALE_SUFFIXES_DEV = {"", "ात", "ाला", "ांना", "ाचा", "ाची", "ाचे", "ांचा", "ांची",
                      "ांचे", "ांत", "ापर्यंत", "ांपर्यंत", "ाच", "ला", "त", "ची", "चा",
                      "चे", "पर्यंत"}

# fraction prefixes need a number after them: sava do lakh = 2.25 lakh
FRAC_PREFIX_DEV = {"सवा": 0.25, "सव्वा": 0.25, "पौने": -0.25, "पावणे": -0.25,
                   "पाउणे": -0.25, "साढे": 0.5, "साडे": 0.5}
FRAC_PREFIX_LATIN = {"sava": 0.25, "savva": 0.25, "sawa": 0.25, "sawaa": 0.25,
                     "paune": -0.25, "pone": -0.25, "paun": -0.25, "pavne": -0.25,
                     "paavne": -0.25, "pauney": -0.25,
                     "saadhe": 0.5, "sadhe": 0.5, "sade": 0.5, "saade": 0.5,
                     "sadhey": 0.5, "saadey": 0.5}
# fixed fractions: dedh lakh = 1.5 lakh
FRAC_FIXED_DEV = {"डेढ": 1.5, "दीड": 1.5, "ढाई": 2.5, "अढाई": 2.5, "अडीच": 2.5,
                  "आधा": 0.5, "अर्धा": 0.5, "पाव": 0.25}
FRAC_FIXED_LATIN = {"dedh": 1.5, "deedh": 1.5, "dhedh": 1.5, "dedha": 1.5,
                    "deed": 1.5, "did": 1.5,
                    "dhai": 2.5, "dhaai": 2.5, "adhai": 2.5, "adhaai": 2.5,
                    "adich": 2.5, "adeech": 2.5, "aadich": 2.5,
                    "adha": 0.5, "aadha": 0.5, "ardha": 0.5}

CURRENCY_DEV = {"रुपये", "रुपए", "रुपया", "रुपयों", "रुपै", "रु", "रू", "रुपयांना",
                "रुपयात", "रुपयाला", "रुपयांत", "रुपयांचा", "रुपयांची", "रुपयांचे"}
CURRENCY_LATIN_RE = re.compile(r"^(rs|inr|rup[aeiy]\w*)$")

PERCENT_DEV_PREFIX = ("प्रतिशत", "परसेंट", "पर्सेंट", "टक्क", "टके")
PERCENT_LATIN = {"percent", "percentage", "pct", "takke", "takka"}

MONTHS_LATIN = {"january", "february", "march", "april", "may", "june", "july",
                "august", "september", "october", "november", "december", "jan",
                "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct",
                "nov", "dec"}
DATE_LATIN = {"tarikh", "tareekh", "tarik", "tarakh", "date", "dated"} | MONTHS_LATIN
DATE_DEV_PREFIX = ("तारीख", "तारख", "तारीक", "दिनांक", "जनवरी", "फरवरी", "मार्च",
                   "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर",
                   "नवंबर", "दिसंबर", "जानेवारी", "फेब्रुवारी", "एप्रिल", "जुलै",
                   "ऑगस्ट", "सप्टेंबर", "ऑक्टोबर", "नोव्हेंबर", "डिसेंबर")
GLUED_DATE = {"th", "st", "nd", "rd"}

TIME_LATIN = {"baje", "baja", "bajay", "vajta", "vajata", "vaje", "am", "pm", "clock",
              "oclock", "minute", "minutes", "min", "mins", "second", "seconds", "sec",
              "hour", "hours", "hr", "hrs", "ghanta", "ghante", "din", "dino", "day",
              "days", "divas", "mahina", "mahine", "month", "months", "saal",
              "year", "years", "yr", "hafta", "hafte", "week", "weeks"}
TIME_DEV_PREFIX = ("बजे", "बजक", "वाज", "मिनट", "मिनि", "सेकंद", "सेकंड", "घंट",
                   "तास", "दिन", "दिवस", "महीन", "महिन", "साल", "वर्ष", "हफ्त",
                   "आठवड")

UNIT_LATIN = {"piece", "pieces", "pcs", "pc", "nos", "unit", "units", "kg", "kgs", "kilo",
              "kilos", "gram", "grams", "gm", "litre", "litres", "liter", "liters", "ltr",
              "meter", "meters", "metre", "metres", "mtr", "feet", "foot", "ft", "sq",
              "sqft", "square", "acre", "acres", "guntha", "gunthe", "bhk", "flat",
              "flats", "box", "boxes", "bag", "bags", "ton", "tons", "tonne", "quintal",
              "dozen", "set", "sets", "packet", "packets", "bottle", "bottles", "item",
              "items", "people", "persons", "log", "nag", "peti", "carton", "cartons",
              "roll", "rolls", "sheet", "sheets", "bundle", "bundles", "brass",
              "trolley", "trip", "trips"}
UNIT_DEV_PREFIX = ("पीस", "पिस", "नग", "किलो", "ग्राम", "लीटर", "लिटर", "मीटर",
                   "फुट", "फूट", "फीट", "स्क्वेअर", "स्क्वायर", "स्क्वेयर", "एकर",
                   "गुंठ", "फ्लैट", "फ्लॅट", "बीएचके", "बॉक्स", "बोरी", "बोरे", "पोती",
                   "टन", "क्विंटल", "दर्जन", "डझन", "सेट", "पॅकेट", "पैकेट", "बॉटल",
                   "बोतल", "लोग", "लोक", "यूनिट", "युनिट", "ब्रास", "ट्रॉली", "गाड्या")

ORDER_LATIN = {"number", "num", "id", "invoice", "challan", "receipt", "ref",
               "reference", "order", "pin", "pincode", "code"}
ORDER_DEV = {"नंबर", "नम्बर", "क्रमांक", "ऑर्डर", "इनवॉइस", "पावती", "चलान",
             "पिन", "पिनकोड", "कोड"}

PER_LATIN = {"per", "prati", "pratee", "each"}
PER_DEV = {"प्रति"}

AND_LATIN = {"and", "aur", "ani"}
AND_DEV = {"और", "आणि", "व"}
RANGE_LATIN = {"se", "to", "te", "or", "ya"}
RANGE_DEV = {"से", "ते", "या", "किंवा"}

CONTEXT_LATIN = {
    "price", "prices", "rate", "rates", "cost", "costs", "costing", "amount", "total",
    "budget", "discount", "offer", "quote", "quoted", "quotation", "final", "payment",
    "pay", "paid", "advance", "emi", "deposit", "booking", "charge", "charges", "fee",
    "fees", "mrp", "kimat", "keemat", "kimmat", "bhav", "bhaav", "dar", "deal", "worth",
    "value", "lagega", "lagenge", "lagegi", "padega", "padegi", "paise", "paisa",
}
CONTEXT_DEV = {
    "कीमत", "किंमत", "किमत", "भाव", "दर", "रेट", "प्राइस", "प्राईस", "बजट", "बजेट",
    "डिस्काउंट", "डिस्काऊंट", "ऑफर", "पेमेंट", "एडवांस", "ॲडव्हान्स", "टोटल",
    "अमाउंट", "कोटेशन", "फायनल", "फाइनल", "लगेगा", "लगेंगे", "पड़ेगा", "पडेगा",
    "पडेल", "पडतील", "लागतील", "लागेल", "डील", "मूल्य", "रक्कम", "पैसे",
}


# ---------------------------------------------------------------- built tables

def _spread(table: dict[int, str], key) -> dict[str, int]:
    out: dict[str, int] = {}
    for value, words in table.items():
        for w in words.split():
            out[key(w)] = value
    return out


def build_tables():
    dev_num: dict[str, int] = {}
    conflicts: list[str] = []
    for table in (HINDI_DEV, MARATHI_DEV):
        for k, v in _spread(table, norm_dev).items():
            if k in dev_num and dev_num[k] != v:
                conflicts.append(f"{k}: {dev_num[k]} vs {v}")
            dev_num[k] = v
    lat_num: dict[str, int] = {}
    for table in (HINDI_LATIN, MARATHI_LATIN, ENGLISH):
        for k, v in _spread(table, latin_key).items():
            if k in lat_num and lat_num[k] != v:
                conflicts.append(f"{k}: {lat_num[k]} vs {v}")
            lat_num[k] = v
    return dev_num, lat_num, conflicts


DEV_NUM, LATIN_NUM, CONFLICTS = build_tables()


def _keys(words, key):
    return {key(w): v for w, v in words.items()} if isinstance(words, dict) else {key(w) for w in words}


DEV_SCALE = _keys(SCALES_DEV, norm_dev)
LATIN_SCALE = _keys(SCALES_LATIN, latin_key)
DEV_FRAC_PREFIX = _keys(FRAC_PREFIX_DEV, norm_dev)
LATIN_FRAC_PREFIX = _keys(FRAC_PREFIX_LATIN, latin_key)
DEV_FRAC_FIXED = _keys(FRAC_FIXED_DEV, norm_dev)
LATIN_FRAC_FIXED = _keys(FRAC_FIXED_LATIN, latin_key)
DEV_CURRENCY = _keys(CURRENCY_DEV, norm_dev)
LATIN_PERCENT = _keys(PERCENT_LATIN, latin_key)
LATIN_DATE = _keys(DATE_LATIN, latin_key)
LATIN_TIME = _keys(TIME_LATIN, latin_key)
LATIN_UNIT = _keys(UNIT_LATIN, latin_key)
LATIN_ORDER = _keys(ORDER_LATIN, latin_key)
DEV_ORDER = _keys(ORDER_DEV, norm_dev)
LATIN_PER = _keys(PER_LATIN, latin_key)
DEV_PER = _keys(PER_DEV, norm_dev)
LATIN_AND = _keys(AND_LATIN, latin_key)
DEV_AND = _keys(AND_DEV, norm_dev)
LATIN_RANGE = _keys(RANGE_LATIN, latin_key)
DEV_RANGE = _keys(RANGE_DEV, norm_dev)
LATIN_CONTEXT = _keys(CONTEXT_LATIN, latin_key)
DEV_CONTEXT = _keys(CONTEXT_DEV, norm_dev)
DEV_PERCENT_PREFIX = tuple(norm_dev(p) for p in PERCENT_DEV_PREFIX)
DEV_DATE_PREFIX = tuple(norm_dev(p) for p in DATE_DEV_PREFIX)
DEV_TIME_PREFIX = tuple(norm_dev(p) for p in TIME_DEV_PREFIX)
DEV_UNIT_PREFIX = tuple(norm_dev(p) for p in UNIT_DEV_PREFIX)
