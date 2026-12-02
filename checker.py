"""Deterministic sentence-level evidence checker."""
import re

SUPPORTED = 0.8
PARTIAL = 0.4
CONFLICT = 0.5
STOP = set('a an the is are was were be been being of to in on at for from by with and or as it its this that can may will must within than you your we our they he she do does have has get if'.split())
NUMBER = re.compile(r'(?<!\w)[+-]?\d+(?:,\d{3})*(?:\.\d+)?%?')


def sentences(text):
    # Split terminal punctuation followed by whitespace, not decimal points.
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+', text) if s.strip()]


def words(text):
    tokens = re.findall(r'[a-z]+', NUMBER.sub(' ', text.lower()))
    # Conservative plural stripping; not a full linguistic stemmer.
    def singular(w):
        if len(w) > 4 and w.endswith('ies'):
            return w[:-3] + 'y'
        if len(w) > 4 and w.endswith(('ches', 'shes', 'xes', 'sses', 'zzes')):
            return w[:-2]
        if len(w) > 3 and w.endswith('s') and not w.endswith(('ss', 'us', 'is')):
            return w[:-1]
        return w
    return {singular(w) for w in tokens if w not in STOP}


def has_negation(text):
    # Keep contractions intact when detecting negation.
    return bool(re.search(r"\b(?:not|no|never|[a-z]+n['’]t)\b", text.lower()))


def check(reference: str, answer: str) -> list[dict]:
    evidence = [(s, words(s), set(NUMBER.findall(s))) for s in sentences(reference)]
    results = []
    for claim in sentences(answer):
        cw, cn = words(claim), set(NUMBER.findall(claim))
        # No content words means no lexical evidence, even for numeric-only claims.
        score, best, bn = 0.0, None, set()
        if cw and evidence:
            best, bw, bn = max(evidence, key=lambda e: len(cw & e[1]))
            score = len(cw & bw) / len(cw)
            if not score:
                best, bn = None, set()
        missing = cn - bn
        # A missing claim number conflicts only when evidence has an unmatched number.
        if best is not None and has_negation(claim) != has_negation(best):
            verdict, reason = 'contradicted', 'Negation mismatch.'
        elif score >= CONFLICT and missing and bn - cn:
            verdict, reason = 'contradicted', 'Conflicting numerical values.'
        elif score >= SUPPORTED and not missing:
            verdict, reason = 'supported', 'High overlap and all claim numbers match.'
        elif score >= PARTIAL:
            verdict, reason = 'partial', 'Missing numerical evidence.' if missing else 'Incomplete content-word overlap.'
        else:
            verdict, reason = 'unsupported', 'No content words.' if not cw else 'Insufficient content-word overlap.'
        results.append(dict(claim=claim, verdict=verdict, evidence=best, score=score, reason=reason))
    return results
