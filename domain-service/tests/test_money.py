"""Tests for the Money domain value object."""
import pytest
from domain_service.models.money import Money


class TestMoneyConstruction:
    """Tests for Money construction and validation."""

    def test_money_of_factory_returns_instance_with_correct_amount(self):
        money = Money.of(100)
        assert money.amount == 100

    def test_money_of_zero_returns_instance_with_zero_amount(self):
        money = Money.of(0)
        assert money.amount == 0

    def test_money_direct_construction_with_positive_amount(self):
        money = Money(100)
        assert money.amount == 100

    def test_money_direct_construction_with_zero(self):
        money = Money(0)
        assert money.amount == 0

    def test_money_negative_amount_raises_value_error(self):
        with pytest.raises(ValueError):
            Money(-1)

    def test_money_large_negative_amount_raises_value_error(self):
        with pytest.raises(ValueError):
            Money(-999999)

    def test_money_is_immutable(self):
        money = Money(100)
        with pytest.raises((AttributeError, TypeError)):
            money.amount = 200  # type: ignore


class TestMoneyAdd:
    """Tests for Money addition."""

    def test_add_two_positive_amounts(self):
        result = Money(100).add(Money(50))
        assert result.amount == 150

    def test_add_zero_to_money(self):
        result = Money(100).add(Money(0))
        assert result.amount == 100

    def test_add_money_to_zero(self):
        result = Money(0).add(Money(50))
        assert result.amount == 50

    def test_add_returns_new_money_instance(self):
        m1 = Money(100)
        m2 = Money(50)
        result = m1.add(m2)
        assert result is not m1
        assert result is not m2

    def test_add_large_amounts(self):
        result = Money(10**18).add(Money(10**18))
        assert result.amount == 2 * 10**18


class TestMoneySubtract:
    """Tests for Money subtraction."""

    def test_subtract_smaller_from_larger(self):
        result = Money(100).subtract(Money(50))
        assert result.amount == 50

    def test_subtract_equal_amounts_gives_zero(self):
        result = Money(100).subtract(Money(100))
        assert result.amount == 0

    def test_subtract_zero_from_money(self):
        result = Money(100).subtract(Money(0))
        assert result.amount == 100

    def test_subtract_larger_from_smaller_raises_value_error(self):
        with pytest.raises(ValueError):
            Money(50).subtract(Money(100))

    def test_subtract_any_from_zero_raises_value_error(self):
        with pytest.raises(ValueError):
            Money(0).subtract(Money(1))

    def test_subtract_returns_new_money_instance(self):
        m1 = Money(100)
        m2 = Money(50)
        result = m1.subtract(m2)
        assert result is not m1
        assert result is not m2


class TestMoneyIsPositiveOrZero:
    """Tests for is_positive_or_zero method."""

    def test_positive_amount_is_positive_or_zero(self):
        assert Money(100).is_positive_or_zero() is True

    def test_zero_amount_is_positive_or_zero(self):
        assert Money(0).is_positive_or_zero() is True

    def test_large_amount_is_positive_or_zero(self):
        assert Money(10**18).is_positive_or_zero() is True


class TestMoneyComparisons:
    """Tests for Money comparison operations."""

    def test_is_greater_than_or_equal_to_smaller(self):
        assert Money(100).is_greater_than_or_equal_to(Money(50)) is True

    def test_is_greater_than_or_equal_to_equal(self):
        assert Money(100).is_greater_than_or_equal_to(Money(100)) is True

    def test_is_not_greater_than_or_equal_to_larger(self):
        assert Money(50).is_greater_than_or_equal_to(Money(100)) is False

    def test_is_greater_than_larger(self):
        assert Money(100).is_greater_than(Money(50)) is True

    def test_is_not_greater_than_equal(self):
        assert Money(100).is_greater_than(Money(100)) is False

    def test_is_not_greater_than_smaller(self):
        assert Money(50).is_greater_than(Money(100)) is False


class TestMoneyEquality:
    """Tests for Money equality."""

    def test_equal_amounts_are_equal(self):
        assert Money(100) == Money(100)

    def test_different_amounts_are_not_equal(self):
        assert Money(100) != Money(50)

    def test_zero_amounts_are_equal(self):
        assert Money(0) == Money(0)


class TestMoneyZeroConstant:
    """Tests for the ZERO constant."""

    def test_zero_constant_has_zero_amount(self):
        assert Money.ZERO.amount == 0

    def test_zero_constant_is_money_instance(self):
        assert isinstance(Money.ZERO, Money)
