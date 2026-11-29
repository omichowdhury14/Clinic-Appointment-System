"""Strategy pattern (behavioral) + a small factory function to pick a strategy."""
from abc import ABC, abstractmethod


class DiscountStrategy(ABC):
    @abstractmethod
    def apply(self, price):
        ...


class NoDiscount(DiscountStrategy):
    def apply(self, price):
        return round(price, 2)


class SeniorDiscount(DiscountStrategy):
    def apply(self, price):
        return round(price * 0.80, 2)


class StudentDiscount(DiscountStrategy):
    def apply(self, price):
        return round(price * 0.90, 2)


_STRATEGIES = {"none": NoDiscount, "senior": SeniorDiscount, "student": StudentDiscount}


def get_discount(kind):
    if kind not in _STRATEGIES:
        raise ValueError(f"Unknown discount: {kind}")
    return _STRATEGIES[kind]()
