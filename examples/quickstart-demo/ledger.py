"""Minimal balance-conservation ledger for the 10-second overlord-mode quickstart demo.

Pure Python 3.10+ standard library only.
"""

from __future__ import annotations

from typing import Mapping


class Ledger:
    """In-memory integer balance ledger enforcing non-negativity and total-supply conservation."""

    def __init__(self, initial_balances: Mapping[str, int], *, buggy_mode: bool = False) -> None:
        if not initial_balances:
            raise ValueError("initial_balances must contain at least one account")
        cleaned: dict[str, int] = {}
        for acct, bal in initial_balances.items():
            if not isinstance(acct, str) or not acct:
                raise ValueError(f"Invalid account name: {acct!r}")
            if isinstance(bal, bool) or not isinstance(bal, int) or bal < 0:
                raise ValueError(f"Initial balance for '{acct}' must be a non-negative int")
            cleaned[acct] = bal
        self._balances: dict[str, int] = cleaned
        self._initial_total: int = sum(cleaned.values())
        self.buggy_mode: bool = buggy_mode

    @property
    def initial_total(self) -> int:
        return self._initial_total

    def total_supply(self) -> int:
        return sum(self._balances.values())

    def balance(self, account: str) -> int:
        return self._balances[account]

    def accounts(self) -> tuple[str, ...]:
        return tuple(self._balances.keys())

    def transfer(self, src: str, dst: str, amount: int) -> bool:
        """Transfer amount from src to dst. Returns False when src has insufficient funds."""
        if src not in self._balances:
            raise KeyError(f"Unknown source account: {src!r}")
        if dst not in self._balances:
            raise KeyError(f"Unknown destination account: {dst!r}")
        if isinstance(amount, bool) or not isinstance(amount, int) or amount < 0:
            raise ValueError(f"Transfer amount must be a non-negative integer, got {amount!r}")
        if amount == 0:
            return True
        if self._balances[src] < amount:
            return False

        if self.buggy_mode:
            # Subtle self-transfer duplication defect: reading both balances before
            # writing causes dst write to overwrite src debit when src == dst.
            src_bal = self._balances[src]
            dst_bal = self._balances[dst]
            self._balances[src] = src_bal - amount
            self._balances[dst] = dst_bal + amount
            return True

        if src == dst:
            return True
        self._balances[src] -= amount
        self._balances[dst] += amount
        return True

    def check_invariants(self) -> tuple[bool, str]:
        """Verify non-negative balances and strict total-supply conservation."""
        for acct, bal in self._balances.items():
            if bal < 0:
                return False, f"negative balance on '{acct}': {bal}"
        total = self.total_supply()
        if total != self._initial_total:
            return (
                False,
                f"total supply mismatch: actual={total} expected={self._initial_total}",
            )
        return True, "ok"
