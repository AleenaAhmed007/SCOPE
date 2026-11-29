"""Data-collection cutoff for period aggregates.

Scheduled delivery dates extend past the last recorded delivery, so periods
after that point hold only the few shipments logged before collection stopped.
Aggregating them yields artificial drops (near-zero volume, zero late rate)
that reflect truncation, not operations.
"""

from __future__ import annotations

import pandas as pd

DELIVERY_COL = "Delivered_To_Client_Date_Parsed"


def observation_cutoff(shipments: pd.DataFrame) -> pd.Timestamp | None:
    """Last observed actual delivery date across the full dataset.

    Compute this on the complete shipment table, not on a subset, so every
    series shares one collection cutoff.
    """
    if DELIVERY_COL not in shipments:
        return None
    last = pd.to_datetime(shipments[DELIVERY_COL], errors="coerce").max()
    return None if pd.isna(last) else pd.Timestamp(last)


def drop_unobserved_periods(
    grouped: pd.DataFrame, cutoff: pd.Timestamp | None
) -> pd.DataFrame:
    """Drop periods whose label (the period end for "W"/"ME") is after the cutoff.

    A period that ends after the cutoff was only partly observed.
    """
    if cutoff is None:
        return grouped
    return grouped[grouped["period_start"] <= cutoff].reset_index(drop=True)
