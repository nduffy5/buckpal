"""Account domain model."""
from __future__ import annotations
from typing import Optional, List
from domain_service.model.money import Money


class AccountId:
    """Unique identifier for an Account."""

    def __init__(self, value: int) -> None:
        self._value = value

    @property
    def value(self) -> int:
        return self._value

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, AccountId):
            return NotImplemented
        return self._value == other._value

    def __hash__(self) -> int:
        return hash(self._value)

    def __repr__(self) -> str:
        return f"AccountId({self._value})"


class Activity:
    """A money transfer activity between Accounts."""

    def __init__(
        self,
        owner_account_id: AccountId,
        source_account_id: AccountId,
        target_account_id: AccountId,
        money: Money,
    ) -> None:
        self.owner_account_id = owner_account_id
        self.source_account_id = source_account_id
        self.target_account_id = target_account_id
        self.money = money


class ActivityWindow:
    """A window of account activities."""

    def __init__(self, activities: Optional[List[Activity]] = None) -> None:
        self._activities: List[Activity] = activities if activities is not None else []

    def add_activity(self, activity: Activity) -> None:
        self._activities.append(activity)

    def calculate_balance(self, account_id: AccountId) -> Money:
        deposit_balance = Money.ZERO
        for a in self._activities:
            if a.target_account_id == account_id:
                deposit_balance = Money.add(deposit_balance, a.money)

        withdrawal_balance = Money.ZERO
        for a in self._activities:
            if a.source_account_id == account_id:
                withdrawal_balance = Money.add(withdrawal_balance, a.money)

        return Money.add(deposit_balance, withdrawal_balance.negate())

    @property
    def activities(self) -> List[Activity]:
        return list(self._activities)


class Account:
    """
    An account that holds a certain amount of money.

    An Account object only contains a window of the latest account activities.
    The total balance of the account is the sum of a baseline balance that was
    valid before the first activity in the window and the sum of the activity values.
    """

    def __init__(
        self,
        account_id: Optional[AccountId],
        baseline_balance: Money,
        activity_window: ActivityWindow,
    ) -> None:
        self._id = account_id
        self._baseline_balance = baseline_balance
        self._activity_window = activity_window

    @classmethod
    def without_id(cls, baseline_balance: Money, activity_window: ActivityWindow) -> "Account":
        """Create an Account without an ID (not yet persisted)."""
        return cls(None, baseline_balance, activity_window)

    @classmethod
    def with_id(
        cls,
        account_id: AccountId,
        baseline_balance: Money,
        activity_window: ActivityWindow,
    ) -> "Account":
        """Create an Account with an ID (reconstituted from persistence)."""
        return cls(account_id, baseline_balance, activity_window)

    @property
    def id(self) -> Optional[AccountId]:
        return self._id

    @property
    def baseline_balance(self) -> Money:
        return self._baseline_balance

    @property
    def activity_window(self) -> ActivityWindow:
        return self._activity_window

    def calculate_balance(self) -> Money:
        """Calculate the total balance by adding activity values to the baseline balance."""
        return Money.add(
            self._baseline_balance,
            self._activity_window.calculate_balance(self._id),
        )

    def withdraw(self, money: Money, target_account_id: AccountId) -> bool:
        """Attempt to withdraw money from this account."""
        if not self._may_withdraw(money):
            return False
        activity = Activity(
            owner_account_id=self._id,
            source_account_id=self._id,
            target_account_id=target_account_id,
            money=money,
        )
        self._activity_window.add_activity(activity)
        return True

    def deposit(self, money: Money, source_account_id: AccountId) -> bool:
        """Deposit money into this account."""
        activity = Activity(
            owner_account_id=self._id,
            source_account_id=source_account_id,
            target_account_id=self._id,
            money=money,
        )
        self._activity_window.add_activity(activity)
        return True

    def _may_withdraw(self, money: Money) -> bool:
        return Money.add(self.calculate_balance(), money.negate()).is_positive_or_zero()
