# Windowed dataset EDA (W=128, stride=16)

| split | sliding windows | with >=1 pattern | patterns/window (mean, those >0) | ignored heatmap share | pattern windows (1 per pattern) |
|---|---|---|---|---|---|
| train | 474,566 | 2.7% | 0.03, 1.04 | 1.0% | 2,318 |
| val | 83,308 | 2.8% | 0.03, 1.03 | 1.0% | 426 |
| test | 80,379 | 2.4% | 0.02, 1.02 | 1.4% | 374 |

Sliding windows are mostly background; training batches must oversample `pattern windows` (random position, pattern fully inside) next to random sliding windows.

