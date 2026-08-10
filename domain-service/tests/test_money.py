"""Tests for the Money domain value object."""
import pytest
from domain_service.models.money import Money


class TestMoneyConstruction:
    def test_of_factory_returns_money_with_correct_amount(self):
        m = Money.of(100)
        assert m.amount == 100

    def test_direct_construction_with_positive_amount(self):
        m = Money(amount=100)
        assert m.amount == 100

    def test_construction_with_zero_is_valid(self):
        m = Money(amount=0)
        assert m.amount == 0

    def test_construction_with_negative_raises_value_error(self):
        with pytest.raises(ValueError):
            Money(amount=-1)

    def test_of_with_large_integer(self):
        large = 10 ** 30
        m = Money.of(large)
        assert m.amount == large


class TestMoneyImmutability:
    def test_money_is_immutable(self):
        m = Money(amount=100)
        with pytest.raises((AttributeError, TypeError)):
            m.amount = 200  # type: ignore[misc]


class TestMoneyAdd:
    def test_add_returns_sum(self):
        result = Money(amount=100).add(Money(amount=50))
        assert result.amount == 150

    def test_add_zero(self):
        result = Money(amount=100).add(Money(amount=0))
        assert result.amount == 100

    def test_add_returns_new_instance(self):
        a = Money(amount=100)
        b = Money(amount=50)
        result = a.add(b)
        assert result is not a
        assert result is not b


class TestMoneySubtract:
    def test_subtract_returns_difference(self):
        result = Money(amount=100).subtract(Money(amount=50))
        assert result.amount == 50

    def test_subtract_to_zero(self):
        result = Money(amount=100).subtract(Money(amount=100))
        assert result.amount == 0

    def test_subtract_larger_raises_value_error(self):
        with pytest.raises(ValueError):
            Money(amount=50).subtract(Money(amount=100))

    def test_subtract_returns_new_instance(self):
        a = Money(amount=100)
        b = Money(amount=50)
        result = a.subtract(b)
        assert result is not a
        assert result is not b


class TestMoneyIsPositiveOrZero:
    def test_positive_amount_returns_true(self):
        assert Money(amount=100).is_positive_or_zero() is True

    def test_zero_amount_returns_true(self):
        assert Money(amount=0).is_positive_or_zero() is True


class TestMoneyComparisons:
    def test_is_greater_than_or_equal_to_smaller(self):
        assert Money(amount=100).is_greater_than_or_equal_to(Money(amount=50)) is True

    def test_is_greater_than_or_equal_to_equal(self):
        assert Money(amount=100).is_greater_than_or_equal_to(Money(amount=100)) is True

    def test_is_greater_than_or_equal_to_larger_returns_false(self):
        assert Money(amount=50).is_greater_than_or_equal_to(Money(amount=100)) is False

    def test_is_positive_true_for_positive(self):
        assert Money(amount=1).is_positive() is True

    def test_is_positive_false_for_zero(self):
        assert Money(amount=0).is_positive() is False


class TestMoneyZeroConstant:
    def test_zero_constant_has_amount_zero(self):
        assert Money.ZERO.amount == 0
