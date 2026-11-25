"""A tiny example the setup check turns into a graph. Not part of any real program."""


def price_with_tax(price, rate):
    return round(price * (1 + rate), 2)


def cart_total(prices, rate):
    return sum(price_with_tax(p, rate) for p in prices)


if __name__ == "__main__":
    print(cart_total([10, 20], 0.05))
