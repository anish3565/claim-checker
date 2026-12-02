# Claim checker

A small deterministic Python 3.9+ checker. No external APIs or runtime dependencies.

Given a reference text (for example a support policy) and an AI answer, it splits the answer into claims and says which ones the reference supports.

## Usage

```python
from checker import check

reference = "Refunds are allowed within 30 days of purchase with a receipt. Refunds take 5 to 7 business days."
answer = "You can get a refund within 30 days if you have a receipt."

for r in check(reference, answer):
    print(r["verdict"], r["score"], r["claim"])
```

Each result contains `claim`, `verdict`, `evidence`, `score`, and `reason`.

## Rules

Split sentences, lowercase, remove stop words and numbers, and strip common English plural endings. Score each reference sentence by the fraction of unique claim content words it contains. Choose the highest score, breaking ties by reference order. Zero overlap or no content words means no evidence and an unsupported verdict.

Apply these rules in order:

- **Contradicted (negation):** overlap >= 0.4, and the claim and the selected evidence differ in negation ("not", "no", "never", "...n't").
- **Contradicted (numbers):** overlap >= 0.5, with both an unmatched claim number and an unmatched evidence number.
- **Supported:** overlap >= 0.8 and every claim number occurs exactly in the selected evidence.
- **Partial:** overlap >= 0.4 and none of the rules above applies (including a claim number missing from the evidence).
- **Unsupported:** otherwise.

Numbers are compared as literal tokens, including decimal points, commas and percent signs. Extra evidence numbers alone do not cause a contradiction. Numeric-only claims are unsupported. The thresholds are named constants at the top of `checker.py`.

## Tests

```sh
python -m pip install -r requirements.txt
python -m pytest -q
```

Three JSON examples in `cases/` share a refund policy and cover supported, unsupported and mixed answers. Nine pytest tests cover these plus edge cases: stop words, negation, empty input and decimals.

## Where it gets it wrong

- **Synonyms and paraphrases.** "You can get your money back" does not match "refund", so a correct answer is marked unsupported.
- **Wrong evidence sentence.** Only the best word-overlap sentence is checked. "Refunds arrive in 2 days" is compared to the 30-day sentence, not "take 5 to 7 business days", so the number conflict is missed and it shows as partial.
- **Negation is simple.** It only looks for "not", "no", "never" and "n't". A claim like "no questions asked" can be wrongly marked contradicted, and words like "unless" or "only" are ignored.
- **One sentence is one claim.** A sentence that makes two claims gets a single verdict, and facts spread across two sentences are not combined.
- **Numbers are literal.** "5 days" and "five days" do not match, and there is no unit conversion.
- Sentence splitting is approximate (for example abbreviations).

## What I would change next

Match by meaning instead of shared words, and compare each claim against every reference sentence that shares its numbers, not only the best word match.