"""Factory (creational) + Adapter (structural) for payment gateways."""
from abc import ABC, abstractmethod


class PaymentGateway(ABC):
    """The interface our system wants."""

    @abstractmethod
    def pay(self, amount):
        ...


class CashGateway(PaymentGateway):
    def pay(self, amount):
        return amount > 0


class ExternalWalletSDK:
    """Pretend third-party library with a DIFFERENT interface (paisa, dict reply)."""

    def make_payment(self, paisa, wallet_no):
        return {"status": "OK" if paisa > 0 else "FAILED"}


class WalletAdapter(PaymentGateway):
    """Adapter: makes the external SDK look like our PaymentGateway."""

    def __init__(self, sdk=None, wallet_no="01700000000"):
        self.sdk = sdk or ExternalWalletSDK()
        self.wallet_no = wallet_no

    def pay(self, amount):
        reply = self.sdk.make_payment(int(round(amount * 100)), self.wallet_no)
        return reply["status"] == "OK"


class PaymentGatewayFactory:
    """Factory: callers ask for a gateway by name."""

    @staticmethod
    def create(kind):
        if kind == "cash":
            return CashGateway()
        if kind == "wallet":
            return WalletAdapter()
        raise ValueError(f"Unknown payment method: {kind}")
