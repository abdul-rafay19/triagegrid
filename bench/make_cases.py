"""Write 100 synthetic symptom descriptions. No real patient data."""
import json
import random
from pathlib import Path

COMPLAINTS = [
    "I have chest pain spreading to my left arm", "I have difficulty breathing and feel tight",
    "my relative has slurred speech and face drooping", "I cut my leg and have heavy bleeding",
    "I have a high fever with a stiff neck", "my throat is swelling after eating peanuts",
    "this is the worst headache of my life", "I have a fever and body aches",
    "I keep vomiting and cannot keep water down", "my wound looks red and may have an infection",
    "I have persistent abdominal pain on the right side", "it is burning when I urinate",
    "I feel dizzy when I stand up", "I have a runny nose and sneezing",
    "I have a mild sore throat", "my lower back is sore after lifting a box",
    "I have a small scrape on my knee", "my eyes are tired from screen use",
    "I have a dry cough", "I have a mild headache after skipping lunch",
]
DURATIONS = ["since this morning", "for two days", "for about a week", "for the last hour", "since last night"]


def main():
    rng = random.Random(42)
    pairs = [(c, d) for c in COMPLAINTS for d in DURATIONS]
    rng.shuffle(pairs)
    cases = [{"id": i, "symptoms": f"{c[0].upper()}{c[1:]} {d}.",
              "age": rng.randint(16, 80), "gender": rng.choice(["male", "female"])}
             for i, (c, d) in enumerate(pairs, 1)]
    out = Path(__file__).parent / "cases.json"
    out.write_text(json.dumps(cases, indent=1))
    print(f"wrote {len(cases)} cases to {out}")


if __name__ == "__main__":
    main()
