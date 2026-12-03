"""AKSARA_SUNDA.EXE - pixel-art hacker quiz. Pure Python stdlib, no installs.
Run:  python app.py   then open http://localhost:8000
"""
import json
import os
import random
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
c = chr

# --- Aksara data (Unicode Sundanese block, U+1B80-U+1BBF) -------------------
NGALAGENA = [
    (c(0x1B8A), "ka"), (c(0x1B8C), "ga"), (c(0x1B8D), "nga"), (c(0x1B8E), "ca"),
    (c(0x1B8F), "ja"), (c(0x1B91), "nya"), (c(0x1B92), "ta"), (c(0x1B93), "da"),
    (c(0x1B94), "na"), (c(0x1B95), "pa"), (c(0x1B98), "ba"), (c(0x1B99), "ma"),
    (c(0x1B9A), "ya"), (c(0x1B9B), "ra"), (c(0x1B9C), "la"), (c(0x1B9D), "wa"),
    (c(0x1B9E), "sa"), (c(0x1BA0), "ha"),
]
SWARA = [
    (c(0x1B83), "a"), (c(0x1B84), "i"), (c(0x1B85), "u"), (c(0x1B86), "ae"),
    (c(0x1B87), "o"), (c(0x1B88), "e"), (c(0x1B89), "eu"),
]
RARANGKEN = [  # (mark, vowel sound, name)
    (c(0x1BA4), "i", "panghulu"), (c(0x1BA5), "u", "panyuku"),
    (c(0x1BA6), "\u00e9", "panéléng"), (c(0x1BA7), "o", "panolong"),
    (c(0x1BA8), "e", "pamepet"), (c(0x1BA9), "eu", "paneuleung"),
]
PAMAEH = c(0x1BAA)
DIGITS = [(c(0x1BB0 + i), str(i)) for i in range(10)]
WORDS = [
    (c(0x1B9E) + c(0x1BA5) + c(0x1B94) + PAMAEH + c(0x1B93), "sunda",
     ["sunda", "sanda", "sinda", "tunda"]),
    (c(0x1B92) + c(0x1BA5) + c(0x1B9C) + c(0x1BA4) + c(0x1B9E) + PAMAEH, "tulis",
     ["tulis", "talis", "tuli", "tilas"]),
]
THEORY = [
    ("The basic consonant letters are called...", "ngalagena",
     ["ngalagena", "swara", "rarangkén", "pamaéh"],
     "Ngalagena are the base consonants, each carrying the vowel 'a'."),
    ("Stand-alone vowel letters are called...", "swara",
     ["swara", "ngalagena", "rarangkén", "angka"],
     "Swara are independent vowels: a, i, u, é, o, e, eu."),
    ("Marks that change or add to a letter's sound are called...", "rarangkén",
     ["rarangkén", "swara", "ngalagena", "angka"],
     "Rarangkén are the diacritics placed around a base letter."),
    ("What does the pamaéh mark do?", "Removes the vowel",
     ["Removes the vowel", "Adds the vowel i", "Doubles the letter", "Makes it a number"],
     "Pamaéh kills the inherent 'a', leaving a bare consonant, like 'n' in 'sun'."),
    ("How many basic ngalagena letters are there?", "18",
     ["14", "18", "23", "7"],
     "The standard set has 18 ngalagena (plus extra letters for foreign sounds)."),
]


def pick_options(answer, pool, n=4):
    others = [x for x in pool if x != answer]
    opts = random.sample(others, n - 1) + [answer]
    random.shuffle(opts)
    return opts


def make(kind, prompt, glyph, answer, options, explain):
    return {"kind": kind, "prompt": prompt, "glyph": glyph,
            "answer": answer, "options": options, "explain": explain}


def build_run():
    """10 nodes, easy to hard."""
    qs = []
    for g, n in random.sample(NGALAGENA, 3):
        qs.append(make("glyph", "Decrypt this symbol", g, n,
                       pick_options(n, [x for _, x in NGALAGENA]),
                       f"{g} is a ngalagena letter read '{n}'."))
    g, n = random.choice(SWARA)
    qs.append(make("glyph", "Decrypt this vowel", g, n,
                   pick_options(n, [x for _, x in SWARA]),
                   f"{g} is a swara (stand-alone vowel) read '{n}'."))
    g, n = random.choice(DIGITS)
    qs.append(make("glyph", "Decode this number", g, n,
                   pick_options(n, [x for _, x in DIGITS]),
                   f"{g} is the Sundanese digit {n}."))
    for base, roman in random.sample(NGALAGENA, 2):
        mark, vowel, name = random.choice(RARANGKEN)
        stem = roman[:-1]
        ans = stem + vowel
        pool = [stem + v for _, v, _ in RARANGKEN] + [roman]
        qs.append(make("glyph", "Decrypt this syllable", base + mark, ans,
                       pick_options(ans, pool),
                       f"{base} ({roman}) + {mark} {name} turns 'a' into '{vowel}' = '{ans}'."))
    base, roman = random.choice(NGALAGENA)
    ans = roman[:-1]
    pool = [roman[:-1] if len(roman) > 1 else roman] + [r[:-1] for _, r in NGALAGENA]
    qs.append(make("glyph", "Decrypt this dead consonant", base + PAMAEH, ans,
                   pick_options(ans, list(dict.fromkeys(pool))),
                   f"Pamaéh strips the 'a' from {base} ({roman}), leaving '{ans}'."))
    g, ans, opts = random.choice(WORDS)
    random.shuffle(opts)
    qs.append(make("glyph", "Decrypt this word", g, ans, opts,
                   f"Read it syllable by syllable: it spells '{ans}'."))
    t, ans, opts, ex = random.choice(THEORY)
    opts = opts[:]
    random.shuffle(opts)
    qs.append(make("theory", t, "", ans, opts, ex))
    return qs


SESSIONS = {}
LIVES = 5


def public(q, i, total):
    return {"index": i + 1, "total": total, "kind": q["kind"], "prompt": q["prompt"],
            "glyph": q["glyph"], "options": q["options"]}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            data = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self.send_json({"error": "bad json"}, 400)

        if self.path == "/api/start":
            token = secrets.token_hex(8)
            qs = build_run()
            SESSIONS[token] = {"qs": qs, "i": 0, "score": 0, "lives": LIVES, "open": True}
            return self.send_json({"token": token, "total": len(qs), "lives": LIVES,
                                   "question": public(qs[0], 0, len(qs))})

        s = SESSIONS.get(data.get("token"))
        if not s:
            return self.send_json({"error": "session expired"}, 410)

        if self.path == "/api/answer":
            if not s["open"]:
                return self.send_json({"error": "already answered"}, 409)
            q = s["qs"][s["i"]]
            try:
                chosen = q["options"][int(data.get("choice"))]
            except (TypeError, ValueError, IndexError):
                return self.send_json({"error": "bad choice"}, 400)
            ok = chosen == q["answer"]
            s["open"] = False
            if ok:
                s["score"] += 1
            else:
                s["lives"] -= 1
            traced = s["lives"] <= 0
            last = s["i"] + 1 >= len(s["qs"])
            return self.send_json({"correct": ok, "answer": q["answer"],
                                   "explain": q["explain"], "score": s["score"],
                                   "lives": s["lives"], "traced": traced,
                                   "done": traced or last})

        if self.path == "/api/next":
            if s["open"] or s["lives"] <= 0 or s["i"] + 1 >= len(s["qs"]):
                return self.send_json({"error": "no next"}, 409)
            s["i"] += 1
            s["open"] = True
            return self.send_json({"question": public(s["qs"][s["i"]], s["i"], len(s["qs"]))})

        self.send_json({"error": "not found"}, 404)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"AKSARA_SUNDA.EXE online -> http://localhost:{port}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
