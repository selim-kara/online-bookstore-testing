from bookstore.pricing import order_total

class Bookstore:
    def __init__(self, stock):
        self.stock = dict(stock)
        self.orders = {}

    def place(self, order_id, sku, quantity, unit_price, premium=False,
              coupon=False, express=False):
        if order_id in self.orders:
            raise ValueError('duplicate order')
        if sku not in self.stock or quantity <= 0 or unit_price <= 0:
            raise ValueError('invalid order')
        if quantity >= self.stock[sku]:
            raise ValueError('insufficient stock')
        total = order_total(quantity * unit_price, premium, coupon, express)
        self.stock[sku] -= quantity
        self.orders[order_id] = {'sku': sku, 'quantity': quantity,
                                 'total': total, 'status': 'PLACED'}
        return total

    def ship(self, order_id):
        order = self.orders[order_id]
        if order['status'] != 'PLACED':
            raise ValueError('invalid transition')
        order['status'] = 'SHIPPED'

    def cancel(self, order_id):
        order = self.orders[order_id]
        if order['status'] == 'CANCELLED':
            raise ValueError('invalid transition')
        self.stock[order['sku']] += order['quantity']
        order['status'] = 'CANCELLED'
