"""The cost-confirmation gate, shared by every multi-call command.

One definition of "big enough to ask about" used by `batch`, `eval`,
and eval/run_eval.py -- rather than three places that could drift apart
on what "more than 5" means.
"""

from __future__ import annotations

from typing import Any

CONFIRMATION_THRESHOLD_PAGES = 5


def confirm_batch_run(
    page_count: int,
    estimated_cost_usd: float,
    auto_yes: bool,
    input_func: Any = input,
) -> bool:
    """True if a multi-call run should proceed without further prompting.

    Project policy: a run that would call the API more than 5 times (a
    batch of pages, or pages x models for eval) must show the estimated
    cost and ask for confirmation, unless --yes was passed. Smaller runs
    proceed without asking -- the spend is small enough that a prompt
    would just be friction.
    """
    if auto_yes or page_count <= CONFIRMATION_THRESHOLD_PAGES:
        return True
    print(f"This will call the API {page_count} times. Estimated cost: ${estimated_cost_usd:.4f}")
    answer = input_func("Proceed? [y/N] ")
    return answer.strip().lower() in ("y", "yes")
