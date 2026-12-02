import json
from pathlib import Path

import pytest
from checker import check


@pytest.mark.parametrize('path', sorted((Path(__file__).parents[1] / 'cases').glob('*.json')))
def test_cases(path):
    case = json.loads(path.read_text())
    assert [r['verdict'] for r in check(case['reference'], case['answer'])] == case['expected']


def test_plural_and_decimal():
    result = check('Refund fees are 2.5%.', 'A refund fee is 2.5%.')[0]
    assert result['verdict'] == 'supported'
    assert result['score'] == 1


def test_missing_number():
    assert check('Refunds are processed promptly.', 'Refunds are processed promptly in 5.')[0]['verdict'] == 'partial'


def test_conflict_at_threshold_and_tie():
    result = check('Refunds take 5 days. Refunds take 10 days.', 'Refunds take 10 weeks overseas immediately.')[0]
    # Three content words overlap? Only refunds and take: 2/5, below threshold.
    assert result['evidence'] == 'Refunds take 5 days.'
    result = check('Refunds take 5 days. Refunds take 10 days.', 'Refunds take 10 weeks overseas.')[0]
    assert result['score'] == 0.5
    assert result['verdict'] == 'contradicted'


def test_empty_and_contentless():
    assert check('Refunds take 5 days.', '') == []
    assert check('', 'Refunds.')[0]['verdict'] == 'unsupported'
    for claim in ('It is.', '5.'):
        result = check('Refunds take 5 days.', claim)[0]
        assert (result['verdict'], result['score'], result['evidence']) == ('unsupported', 0.0, None)


REFUND_POLICY = (
    'Refunds are allowed within 30 days of purchase with a receipt. '
    'Items must be unused. Shipping fees are not refundable. '
    'Refunds take 5 to 7 business days.'
)


def test_refund_paraphrase():
    result = check(REFUND_POLICY, 'You can get a refund within 30 days if you have a receipt.')[0]
    assert result['verdict'] == 'supported'


def test_negation_mismatch():
    result = check(REFUND_POLICY, 'Refunds are not allowed within 30 days of purchase with a receipt.')[0]
    assert (result['verdict'], result['reason']) == ('contradicted', 'Negation mismatch.')
    for marker in ('not', 'no', 'never', "aren't", 'aren’t'):
        for reference, answer in [('Refunds allowed.', f'Refunds {marker} allowed.'),
                                  (f'Refunds {marker} allowed.', 'Refunds allowed.')]:
            result = check(reference, answer)[0]
            assert (result['verdict'], result['reason']) == ('contradicted', 'Negation mismatch.')
