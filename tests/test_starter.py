from bookstore.pricing import shipping_fee
from bookstore.orders import Bookstore


def test_standard_shipping():
    assert shipping_fee(5000, False, False) == 1000


def test_order_reduces_stock():
    shop = Bookstore({'A': 5})
    shop.place('O1', 'A', 2, 2000)
    assert shop.stock['A'] == 3
