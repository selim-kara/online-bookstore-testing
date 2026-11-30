def discount_rate(subtotal, premium, coupon):
    if subtotal < 0:
        raise ValueError('negative subtotal')
    if premium and subtotal >= 10000:
        return 15
    if premium:
        return 10
    if coupon:
        return 5
    return 0


def shipping_fee(subtotal, premium, express):
    if subtotal < 0:
        raise ValueError('negative subtotal')
    if subtotal >= 15000:
        return 0
    if premium:
        return 600
    if express:
        return 1500
    return 1000


def order_total(subtotal, premium, coupon, express):
    discount = subtotal * discount_rate(subtotal, premium, coupon) // 100
    return subtotal - discount + shipping_fee(subtotal, premium, express)
