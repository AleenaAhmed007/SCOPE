# Paper result figures

Generated from the SCOPE run artifacts for the Results section.

| File | Use in Results |
|---|---|
| `fig_late_target.png` | Late-delivery class balance |
| `fig_late_roc_pr.png` | Test ROC / PR curves |
| `fig_late_by_mode.png` | Late rate by shipment mode |
| `fig_delay_hist.png` | Delay distribution (duration) |
| `fig_lstm_late_rate.png` | LSTM late-rate forecast |
| `fig_lstm_volume.png` | LSTM volume forecast |
| `fig_vendor_segments.png` | Vendor segment sizes |
| `fig_shap_summary.png` | SHAP summary for late model |

Copy this folder next to your main `.tex` as `figures/`, or set:

```latex
\graphicspath{{figures/}{docs/paper/figures/}}
```
