"""Regression tests generated from the expanded-suite survivors (M09/M10/M11)."""
import pytest

from bookstore.orders import Bookstore


@pytest.mark.parametrize(('premium', 'coupon', 'express', 'total'), [
    pytest.param(False, False, True, 5500, id='express-forwarded'),
    pytest.param(True, False, True, 4100, id='premium-forwarded'),
    pytest.param(False, True, False, 4800, id='coupon-forwarded'),
])
def test_place_forwards_pricing_flags(premium, coupon, express, total):
    """P2-P5, O2: order placement must use the same selected pricing rules."""
    shop = Bookstore({'A': 5})
    assert shop.place('O1', 'A', 2, 2000, premium, coupon, express) == total
    assert shop.orders['O1']['total'] == total
    assert shop.stock == {'A': 3}
