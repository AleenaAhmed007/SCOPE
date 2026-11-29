"""Period aggregates must exclude periods after the last recorded delivery."""

import pandas as pd

from scope.features.delay_features import build_delay_timeseries
from scope.features.observation import observation_cutoff
from scope.features.volume_features import build_volume_timeseries


def _shipments() -> pd.DataFrame:
    scheduled = pd.to_datetime(["2015-07-10", "2015-08-10", "2015-09-05", "2015-10-20"])
    delivered = pd.to_datetime(["2015-07-12", "2015-08-14", "2015-09-14", None])
    return pd.DataFrame(
        {
            "ID": [1, 2, 3, 4],
            "Scheduled_Delivery_Date_Parsed": scheduled,
            "Delivered_To_Client_Date_Parsed": delivered,
            "is_late": [0, 1, 0, 0],
            "delay_days": [2, 4, 9, 0],
            "Line_Item_Quantity": [10, 20, 30, 40],
        }
    )


def test_cutoff_is_last_delivery():
    assert observation_cutoff(_shipments()) == pd.Timestamp("2015-09-14")


def test_monthly_series_drop_partially_observed_months():
    df = _shipments()
    cutoff = observation_cutoff(df)
    for ts in (
        build_delay_timeseries(df, freq="ME", observation_cutoff=cutoff),
        build_volume_timeseries(df, freq="ME", observation_cutoff=cutoff),
    ):
        # September ends after the 2015-09-14 cutoff, so it and October are dropped.
        assert list(ts["period_start"]) == [pd.Timestamp("2015-07-31"), pd.Timestamp("2015-08-31")]


def test_no_cutoff_keeps_all_periods():
    ts = build_volume_timeseries(_shipments(), freq="ME")
    assert len(ts) == 4
