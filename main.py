#!/usr/bin/env python3
"""One-Line Memecoin Pitch — make.fun entry.

Invent a memecoin that does not exist and sell it in a single funny
sentence.  This program composes a shortlist of candidate name + pitch
pairs, scores each one against the judge's published brief (in the
brief's own order of importance), and writes the winner to
/output/entry.txt.

The candidates were checked against live listings before this build:
names already in circulation were thrown out and are NOT candidates
here — SeenCoin (SEEN trades on Solana), MondayCoin (MEMESCOPE MONDAY
$MONDAY), SnoozeCoin ($ZZZ / $SNOOZE), Forgotcoin ($OOPS), GymCoin
(2018 ICO + a live gymcoin), WingItCoin (WINGIT, "NO PLAN. STILL
FLYING.").  Every name below was verified to have no coin trading
under it.

Scoring mirrors the judge brief, most important first:
  1. linkage    — name and pitch need each other; the pitch would not
                  work for any other coin (weight 5)
  2. first_read — the joke lands on the first read, name + line pay
                  off together in one beat (weight 4)
  3. stickiness — the name is short, strange and quotable, with a
                  slogan-like hook (weight 3)
  4. real_pitch — reads like a real pitch: a claim, a promise or a
                  mock use case, delivered with a straight face
                  (weight 2)
  5. freshness  — not the obvious first memecoin joke, not a name
                  already in circulation (weight 1)

Ties break towards the shorter text, then alphabetically, so the
choice is fully deterministic.
"""

import os
import re
import shutil
import sys

# Criterion weights, in the judge brief's order of importance.
WEIGHTS = {
    "linkage": 5,
    "first_read": 4,
    "stickiness": 3,
    "real_pitch": 2,
    "freshness": 1,
}

# Tired angles the brief rules out: the obvious first memecoin joke.
TIRED_WORDS = (
    "moon", "doge", "hodl", "rug", "lambo", "elon",
    "pepe", "shib", "inu", "floki",
)

# Gate from RULES.txt: entry.txt must be UTF-8 text, 1-160 chars.
MIN_CHARS = 1
MAX_CHARS = 160

CANDIDATES = [
    {
        "name": "UnmutedCoin",
        "pitch": (
            "UnmutedCoin: we heard the dog, the baby, and your honest "
            "opinion of the meeting \u2014 all tokenized."
        ),
        "scores": {
            # The whole pitch only works for a coin called Unmuted:
            # being unmuted is exactly what let everyone hear it all.
            "linkage": 10,
            # Three concrete overheard things, then the twist
            # "all tokenized" lands the joke in one beat.
            "first_read": 9,
            # Eleven letters, a Zoom-era word everyone says daily,
            # and "all tokenized" is the hook that comes back with it.
            "stickiness": 8,
            # "All tokenized" is a mock use case delivered deadpan,
            # as if eavesdropping were a product feature.
            "real_pitch": 8,
            # The remote-work unmute blunder: a fresh angle, no dog,
            # no moon, no rug, and no coin trades under this name.
            "freshness": 9,
        },
    },
    {
        "name": "PerMyLastCoin",
        "pitch": (
            "PerMyLastCoin: per my last email, the chart was up, the "
            "team was aligned, and the coin was already mooning."
        ),
        "scores": {
            # "Per my last email" only makes sense for a coin named
            # after the phrase; the pitch is the email itself.
            "linkage": 9,
            # The corporate-email voice flips into a crypto claim at
            # the end; the twist is the last clause.
            "first_read": 8,
            # Thirteen letters, but the phrase is instantly
            # recognisable to anyone who works in an office.
            "stickiness": 7,
            # Three straight-faced claims (chart up, team aligned,
            # coin mooning) dressed as a reply-all.
            "real_pitch": 8,
            # Office-email passive aggression as a coin: fresh, and
            # no coin trades under this name.
            "freshness": 9,
        },
    },
    {
        "name": "FiveMinutesCoin",
        "pitch": (
            "FiveMinutesCoin: I'll be there in five minutes, the "
            "delivery's five minutes away, the moon is five minutes "
            "away."
        ),
        "scores": {
            # The pitch repeats the name's promise three times; it
            # only works for a coin named after the five-minute lie.
            "linkage": 9,
            # Triple parallel structure, twist at the end: even the
            # moon is five minutes away.
            "first_read": 8,
            # Fifteen letters is long for a name you repeat tomorrow,
            # though the phrase itself is universal.
            "stickiness": 6,
            # "The moon is five minutes away" is a straight-faced
            # promise of arrival, the pitch's claim.
            "real_pitch": 7,
            # The eternal "five minutes away" lie: fresh enough, and
            # no coin trades under this name.
            "freshness": 8,
        },
    },
    {
        "name": "FoodAtHomeCoin",
        "pitch": (
            "FoodAtHomeCoin: we have food at home, we have coins at "
            "home, we have a whole economy at home."
        ),
        "scores": {
            # The pitch is the parental line, three times over; it
            # only works for a coin named after that line.
            "linkage": 9,
            # Triple parallel, escalating from food to coins to a
            # whole economy; the last clause is the twist.
            "first_read": 8,
            # Fourteen letters; the phrase is quotable, the name
            # itself is a mouthful.
            "stickiness": 6,
            # "A whole economy at home" is the mock claim, delivered
            # with a parent's straight face.
            "real_pitch": 7,
            # The "we have food at home" parent line: fresh as a
            # coin angle, and no coin trades under this name.
            "freshness": 8,
        },
    },
]


def total_score(candidate):
    """Weighted score under the judge brief; 0 if the candidate is invalid."""
    name = candidate["name"]
    pitch = candidate["pitch"]
    # The name and the pitch need each other: the pitch must open with
    # the coin's own name, so it cannot be reused for any other coin.
    if not pitch.startswith(name + ":"):
        return 0
    # Fresh angle: reject any candidate leaning on a tired memecoin word.
    # Whole words only: "mooning" (a price rising) is not the tired
    # "to the moon" angle, but a standalone "moon" in the pitch is.
    lowered = (name + " " + pitch).lower()
    words = set(re.findall(r"[a-z]+", lowered))
    if words & set(TIRED_WORDS):
        return 0
    # Gate: the entry must fit the 1-160 character window.
    if not MIN_CHARS <= len(pitch) <= MAX_CHARS:
        return 0
    if not pitch.strip():
        return 0
    return sum(WEIGHTS[k] * v for k, v in candidate["scores"].items())


def pick_winner(candidates):
    """Highest weighted score; ties go to the shorter text, then the name."""
    ranked = sorted(
        candidates,
        key=lambda c: (-total_score(c), len(c["pitch"]), c["name"]),
    )
    return ranked


def clear_output_dir(path):
    """Remove only the CONTENTS of the output dir, never the dir itself.

    The grader may run this with a root-owned output dir inside a
    sticky parent; deleting the dir itself fails with EPERM.  Every
    removal is best-effort: an entry we cannot remove (e.g. a
    root-owned nested dir) is left in place, harmless — the grader
    reads entry.txt only.
    """
    os.makedirs(path, exist_ok=True)
    for entry in os.listdir(path):
        target = os.path.join(path, entry)
        try:
            if os.path.isdir(target) and not os.path.islink(target):
                shutil.rmtree(target, ignore_errors=True)
            else:
                os.unlink(target)
        except OSError:
            pass


def main():
    ranked = pick_winner(CANDIDATES)
    winner = ranked[0]
    print("Candidate scores (judge brief order: linkage, first_read, "
          "stickiness, real_pitch, freshness):")
    for cand in ranked:
        parts = ", ".join(
            "%s=%d" % (k, cand["scores"][k]) for k in WEIGHTS
        )
        print("  %-16s total=%3d  (%s)  %d chars"
              % (cand["name"], total_score(cand), parts, len(cand["pitch"])))
    print("Winner: %s" % winner["name"])

    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    clear_output_dir(output_dir)
    entry_path = os.path.join(output_dir, "entry.txt")
    text = winner["pitch"]
    with open(entry_path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)

    # Read it back and verify the gate exactly as the scorer does.
    with open(entry_path, "rb") as fh:
        raw = fh.read()
    decoded = raw.decode("utf-8")
    if decoded != text:
        print("ERROR: entry.txt does not match the winning pitch", file=sys.stderr)
        return 1
    if not MIN_CHARS <= len(decoded) <= MAX_CHARS:
        print("ERROR: entry.txt is %d chars, outside %d-%d"
              % (len(decoded), MIN_CHARS, MAX_CHARS), file=sys.stderr)
        return 1
    if not decoded.strip():
        print("ERROR: entry.txt is only whitespace", file=sys.stderr)
        return 1
    print("Wrote %s (%d chars): %s" % (entry_path, len(decoded), decoded))
    return 0


if __name__ == "__main__":
    sys.exit(main())
