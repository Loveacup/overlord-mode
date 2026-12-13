"""Unit and property tests for examples/quickstart-demo/ledger.py.

Passes 100% under pure Python stdlib unittest, and automatically upgrades to
Hypothesis when installed.
"""

from __future__ import annotations

from pathlib import Path
import random
import sys
import unittest
from typing import Any, Callable

_DEMO_DIR = Path(__file__).resolve().parent
if str(_DEMO_DIR) not in sys.path:
    sys.path.insert(0, str(_DEMO_DIR))

from ledger import Ledger  # noqa: E402

try:
    from hypothesis import given, settings, strategies as st  # type: ignore[import-not-found]

    _HAS_HYPOTHESIS = True
except ImportError:
    _HAS_HYPOTHESIS = False

    class _StdlibStrategy:
        def __init__(self, draw_fn: Callable[[random.Random], Any]) -> None:
            self._draw_fn = draw_fn

        def draw(self, rng: random.Random) -> Any:
            return self._draw_fn(rng)

    class _StdlibStrategies:
        @staticmethod
        def integers(min_value: int = 0, max_value: int = 100) -> _StdlibStrategy:
            return _StdlibStrategy(lambda rng: rng.randint(min_value, max_value))

        @staticmethod
        def lists(
            elem: _StdlibStrategy,
            min_size: int = 0,
            max_size: int = 20,
        ) -> _StdlibStrategy:
            return _StdlibStrategy(
                lambda rng: [elem.draw(rng) for _ in range(rng.randint(min_size, max_size))]
            )

        @staticmethod
        def tuples(*elems: _StdlibStrategy) -> _StdlibStrategy:
            return _StdlibStrategy(lambda rng: tuple(e.draw(rng) for e in elems))

    st = _StdlibStrategies()  # type: ignore[assignment]

    def given(**kw_strategies: _StdlibStrategy) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            def wrapper(self: unittest.TestCase) -> None:
                rng = random.Random(20260401)
                for _ in range(50):
                    kwargs = {k: strat.draw(rng) for k, strat in kw_strategies.items()}
                    fn(self, **kwargs)

            wrapper.__name__ = fn.__name__
            wrapper.__doc__ = fn.__doc__
            return wrapper

        return decorator

    def settings(**_kwargs: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            return fn

        return decorator


_ACCOUNTS: tuple[str, ...] = ("alice", "bob", "carol", "dave")


class TestQuickstartLedger(unittest.TestCase):
    @settings(max_examples=50)
    @given(
        ops=st.lists(
            st.tuples(
                st.integers(min_value=0, max_value=len(_ACCOUNTS) - 1),
                st.integers(min_value=0, max_value=len(_ACCOUNTS) - 1),
                st.integers(min_value=0, max_value=150),
            ),
            min_size=1,
            max_size=25,
        )
    )
    def test_fixed_ledger_preserves_supply_and_non_negativity(
        self,
        ops: list[tuple[int, int, int]],
    ) -> None:
        ledger = Ledger({acct: 100 for acct in _ACCOUNTS}, buggy_mode=False)
        for src_i, dst_i, amount in ops:
            ledger.transfer(_ACCOUNTS[src_i], _ACCOUNTS[dst_i], amount)
            ok, detail = ledger.check_invariants()
            self.assertTrue(ok, detail)

    def test_self_transfer_duplication_reproduces_in_buggy_mode(self) -> None:
        buggy = Ledger({"alice": 100, "bob": 100}, buggy_mode=True)
        self.assertTrue(buggy.transfer("alice", "alice", 25))
        ok, detail = buggy.check_invariants()
        self.assertFalse(ok)
        self.assertIn("total supply mismatch", detail)

        fixed = Ledger({"alice": 100, "bob": 100}, buggy_mode=False)
        self.assertTrue(fixed.transfer("alice", "alice", 25))
        ok_fixed, detail_fixed = fixed.check_invariants()
        self.assertTrue(ok_fixed, detail_fixed)
        self.assertEqual(fixed.balance("alice"), 100)

    def test_insufficient_funds_and_zero_transfer_are_safe(self) -> None:
        ledger = Ledger({"alice": 10, "bob": 5}, buggy_mode=False)
        self.assertFalse(ledger.transfer("alice", "bob", 11))
        self.assertTrue(ledger.transfer("alice", "bob", 0))
        self.assertEqual(ledger.balance("alice"), 10)
        self.assertEqual(ledger.balance("bob"), 5)
        with self.assertRaises(ValueError):
            ledger.transfer("alice", "bob", -1)


if __name__ == "__main__":
    unittest.main()
