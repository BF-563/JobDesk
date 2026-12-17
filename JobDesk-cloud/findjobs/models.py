# Adapted from findjobs 9e3612a. Replaced pydantic with dataclass.
from dataclasses import dataclass
from types import SimpleNamespace as Job
@dataclass
class SalaryRange:
    """Normalised monthly salary in CNY (or the platform's native currency).

    Chinese platforms quote salary as "15-25K·14薪". We normalise to a monthly
    low/high in thousands-of-yuan and keep the raw string for display.
    """

    low: float | None = None       # monthly, in thousands (e.g. 15.0 == 15K)
    high: float | None = None
    months: float | None = None    # 13薪 / 14薪 ... annual month count
    currency: str = "CNY"
    raw: str | None = None

    @property
    def midpoint(self) -> float | None:
        if self.low is not None and self.high is not None:
            return (self.low + self.high) / 2
        return self.low or self.high

    def overlaps(self, want_low: float | None, want_high: float | None) -> bool:
        """True if this range overlaps the candidate's desired [low, high]."""
        if want_low is None and want_high is None:
            return True
        lo = self.low if self.low is not None else (self.high or 0)
        hi = self.high if self.high is not None else (self.low or float("inf"))
        wlo = want_low if want_low is not None else 0
        whi = want_high if want_high is not None else float("inf")
        return lo <= whi and hi >= wlo



