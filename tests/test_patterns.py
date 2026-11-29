import pytest
from unittest.mock import Mock

from app.patterns.discount import NoDiscount, SeniorDiscount, StudentDiscount, get_discount
from app.patterns.payment import CashGateway, PaymentGatewayFactory, WalletAdapter


@pytest.mark.parametrize("strategy,expected", [
    (NoDiscount(), 500), (SeniorDiscount(), 400), (StudentDiscount(), 450)])
def test_discount_strategies(strategy, expected):
    assert strategy.apply(500) == expected


def test_discount_factory():
    assert isinstance(get_discount("senior"), SeniorDiscount)
    with pytest.raises(ValueError):
        get_discount("vip")


def test_adapter_converts_taka_to_paisa_and_reads_reply():
    sdk = Mock()  # MOCK: the external payment SDK
    sdk.make_payment.return_value = {"status": "OK"}
    assert WalletAdapter(sdk, "01700000000").pay(12.5) is True
    sdk.make_payment.assert_called_once_with(1250, "01700000000")


def test_adapter_reports_failure():
    sdk = Mock()
    sdk.make_payment.return_value = {"status": "FAILED"}
    assert WalletAdapter(sdk).pay(100) is False


def test_payment_factory():
    assert isinstance(PaymentGatewayFactory.create("cash"), CashGateway)
    assert isinstance(PaymentGatewayFactory.create("wallet"), WalletAdapter)
    with pytest.raises(ValueError):
        PaymentGatewayFactory.create("bitcoin")


def test_real_gateways_work_without_mocks():
    assert CashGateway().pay(10) is True
    assert CashGateway().pay(0) is False
    assert WalletAdapter().pay(10) is True
