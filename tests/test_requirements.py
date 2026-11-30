"""Tests derived from the authoritative brief; IDs map to docs/test_design.txt."""
from copy import deepcopy
from itertools import product

import pytest

from bookstore.orders import Bookstore
from bookstore.pricing import discount_rate, order_total, shipping_fee


@pytest.mark.parametrize('subtotal,premium,coupon,expected', [
    (5000, False, False, 0), (5000, False, True, 5),
    (5000, True, False, 10), (5000, True, True, 10),
    (12000, False, False, 0), (12000, False, True, 5),
    (12000, True, False, 15), (12000, True, True, 15),
])
def test_discount_decision_table(subtotal, premium, coupon, expected):
    """P2,P3; D1-D8: complete discount table, including non-stacking."""
    assert discount_rate(subtotal, premium, coupon) == expected


@pytest.mark.parametrize('subtotal,expected', [(9999, 10), (10000, 15), (10001, 15)])
@pytest.mark.parametrize('coupon', [False, True])
def test_premium_discount_boundary(subtotal, expected, coupon):
    """P2; B04-B06: the premium threshold includes equality."""
    assert discount_rate(subtotal, True, coupon) == expected


@pytest.mark.parametrize('premium,flag', list(product([False, True], repeat=2)))
@pytest.mark.parametrize('function', [discount_rate, shipping_fee])
def test_negative_pricing_subtotal(function, premium, flag):
    """P1; B01: reject negative subtotals for every flag pair."""
    with pytest.raises(ValueError):
        function(-1, premium, flag)


@pytest.mark.parametrize('premium,coupon,express', list(product([False, True], repeat=3)))
def test_negative_order_total(premium, coupon, express):
    """P1,P5; B01: the composed total also rejects negative subtotals."""
    with pytest.raises(ValueError):
        order_total(-1, premium, coupon, express)


@pytest.mark.parametrize('premium,coupon,express', list(product([False, True], repeat=3)))
def test_zero_subtotal(premium, coupon, express):
    """P1-P5; B02: zero is valid; the total contains only shipping."""
    assert discount_rate(0, premium, coupon) == (10 if premium else 5 if coupon else 0)
    expected_fee = 500 if premium else 1500 if express else 1000
    assert shipping_fee(0, premium, express) == expected_fee
    assert order_total(0, premium, coupon, express) == expected_fee


@pytest.mark.parametrize('subtotal', [5000, 14999, 15000, 15001])
@pytest.mark.parametrize('premium,express,below_fee', [
    (False, False, 1000), (False, True, 1500),
    (True, False, 500), (True, True, 500),
])
def test_shipping_decisions_and_boundaries(subtotal, premium, express, below_fee):
    """P4; S1-S8 and B07-B09: premium precedence and inclusive free threshold."""
    expected = 0 if subtotal >= 15000 else below_fee
    assert shipping_fee(subtotal, premium, express) == expected


@pytest.mark.parametrize('subtotal,premium,coupon,express,expected', [
    (1, True, False, False, 501), (101, False, True, False, 1096),
    (9999, True, True, False, 9500), (10000, True, True, False, 9000),
    (15000, True, False, True, 12750), (15000, False, True, True, 14250),
    (5000, False, False, True, 6500), (10001, True, False, False, 9001),
])
def test_order_total_examples(subtotal, premium, coupon, express, expected):
    """P2-P5; B03,B17-B19: floor rounding and shipping on original subtotal."""
    assert order_total(subtotal, premium, coupon, express) == expected


@pytest.fixture
def shop():
    return Bookstore({'A': 5, 'B': 9})


@pytest.mark.parametrize('quantity', [1, 2, 4, 5])
def test_valid_order_reserves_stock_and_stores_total(shop, quantity):
    """O1,O2,P5; B11: exact-stock ordering, stored and returned total."""
    total = shop.place('O1', 'A', quantity, 2000)
    expected = quantity * 2000 + 1000
    assert total == expected
    assert shop.stock == {'A': 5 - quantity, 'B': 9}
    assert shop.orders == {'O1': {'sku': 'A', 'quantity': quantity,
                               'total': expected, 'status': 'PLACED'}}


@pytest.mark.parametrize('stock,quantity,price,expected', [(1, 1, 1, 1001), (5, 1, 1, 1001)])
def test_smallest_valid_order(stock, quantity, price, expected):
    """O1,O2; B14,B16: smallest positive stock, quantity and unit price."""
    shop = Bookstore({'A': stock})
    assert shop.place('O1', 'A', quantity, price) == expected
    assert shop.stock['A'] == stock - quantity
    assert shop.orders['O1']['status'] == 'PLACED'


@pytest.mark.parametrize('sku,quantity,price', [
    ('A', -1, 2000), ('A', 0, 2000), ('A', 6, 2000),
    ('A', 1, -1), ('A', 1, 0), ('MISSING', 1, 2000),
])
def test_invalid_order_preserves_all_state(shop, sku, quantity, price):
    """O1; invalid equivalence partitions, B10,B12,B15: atomic rejection."""
    shop.place('EXISTING', 'B', 1, 100)
    before = deepcopy((shop.stock, shop.orders))
    with pytest.raises(ValueError):
        shop.place('NEW', sku, quantity, price)
    assert (shop.stock, shop.orders) == before


@pytest.mark.parametrize('status', ['PLACED', 'SHIPPED', 'CANCELLED'])
def test_duplicate_id_preserves_all_state(shop, status):
    """O1; duplicate IDs remain reserved in all lifecycle states."""
    shop.place('O1', 'A', 2, 2000)
    if status == 'SHIPPED':
        shop.ship('O1')
    elif status == 'CANCELLED':
        shop.cancel('O1')
    before = deepcopy((shop.stock, shop.orders))
    with pytest.raises(ValueError):
        shop.place('O1', 'B', 1, 100)
    assert (shop.stock, shop.orders) == before


def test_out_of_stock_rejection():
    """O1; B13: positive quantity cannot be ordered from zero stock."""
    shop = Bookstore({'A': 0})
    with pytest.raises(ValueError):
        shop.place('O1', 'A', 1, 1)
    assert shop.stock == {'A': 0}
    assert shop.orders == {}


@pytest.mark.parametrize('action,status,stock', [('ship', 'SHIPPED', 3), ('cancel', 'CANCELLED', 5)])
def test_valid_transition(shop, action, status, stock):
    """O2-O4; ST1-ST3: exact inventory effects and preserved order details."""
    shop.place('O1', 'A', 2, 2000)
    expected_order = deepcopy(shop.orders['O1'])
    expected_order['status'] = status
    getattr(shop, action)('O1')
    assert shop.stock == {'A': stock, 'B': 9}
    assert shop.orders == {'O1': expected_order}


@pytest.mark.parametrize('initial_action', ['ship', 'cancel'])
@pytest.mark.parametrize('action', ['ship', 'cancel'])
def test_terminal_transition_preserves_all_state(shop, initial_action, action):
    """O4,O5; ST4-ST7: terminal states reject both actions without effects."""
    shop.place('O1', 'A', 2, 2000)
    getattr(shop, initial_action)('O1')
    before = deepcopy((shop.stock, shop.orders))
    with pytest.raises(ValueError):
        getattr(shop, action)('O1')
    assert (shop.stock, shop.orders) == before


@pytest.mark.parametrize('action', ['ship', 'cancel'])
def test_unknown_order_preserves_all_state(shop, action):
    """O6; ST8-ST9: unknown IDs raise KeyError and preserve existing orders."""
    shop.place('O1', 'A', 2, 2000)
    before = deepcopy((shop.stock, shop.orders))
    with pytest.raises(KeyError):
        getattr(shop, action)('MISSING')
    assert (shop.stock, shop.orders) == before


def test_constructor_copies_initial_stock():
    """O2; separate stores must not share reservations via the input mapping."""
    initial = {'A': 5}
    first, second = Bookstore(initial), Bookstore(initial)
    first.place('O1', 'A', 1, 100)
    assert initial == second.stock == {'A': 5}
    assert second.orders == {}
