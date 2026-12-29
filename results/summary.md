# Results

Each table covers 224 cases: 7 records, 2 training sources, 4 delays and 4 average SNRs. "Within the limit" allows 10% above it, because the limit concerns a long average. A bad second loses more than 20% of what it sent. The ideal knows every coming slot.

## Linear forecaster, loss limit 5%

| Controller | Loss, lowest to highest case | Cases within the limit | Goodput, % of ideal | Worst case | Paused | Bad seconds |
| --- | --- | --- | --- | --- | --- | --- |
| fixed 2 dB margin | 0.00% to 26.46% | 62% | 83.2 | 70.4 | 1.5% | 14.19% |
| limit per slot | 0.00% to 14.02% | 64% | 85.7 | 49.7 | 4.6% | 3.58% |
| outer loop | 0.00% to 9.66% | 98% | 79.6 | 2.3 | 8.3% | 1.76% |
| eased outer loop | 0.00% to 8.26% | 79% | 82.5 | 37.3 | 4.6% | 2.33% |
| scaled margin | 0.00% to 5.93% | 99% | 80.0 | 9.1 | 10.2% | 1.79% |
| price only | 0.00% to 6.28% | 98% | 83.1 | 32.9 | 4.3% | 1.68% |
| priced | 0.00% to 6.03% | 99% | 83.0 | 32.8 | 5.2% | 1.24% |
| best outer loop in hindsight | 0.00% to 5.75% | 99% | 81.6 | 6.9 | 6.5% | 2.66% |

## Linear forecaster, loss limit 1%

| Controller | Loss, lowest to highest case | Cases within the limit | Goodput, % of ideal | Worst case | Paused | Bad seconds |
| --- | --- | --- | --- | --- | --- | --- |
| fixed 2 dB margin | 0.00% to 26.46% | 43% | 83.2 | 70.4 | 1.5% | 14.19% |
| limit per slot | 0.00% to 8.47% | 51% | 78.7 | 28.1 | 8.1% | 1.69% |
| outer loop | 0.00% to 12.14% | 67% | 68.8 | 1.2 | 17.5% | 0.31% |
| eased outer loop | 0.00% to 4.84% | 56% | 75.2 | 10.9 | 9.8% | 0.51% |
| scaled margin | 0.00% to 5.06% | 75% | 73.3 | 1.8 | 17.0% | 0.39% |
| price only | 0.00% to 4.47% | 65% | 75.9 | 19.9 | 7.4% | 0.72% |
| priced | 0.00% to 4.37% | 79% | 75.9 | 20.3 | 8.2% | 0.66% |
| best outer loop in hindsight | 0.00% to 4.80% | 85% | 72.1 | 0.8 | 16.1% | 0.27% |

## Neural forecaster, loss limit 5%

| Controller | Loss, lowest to highest case | Cases within the limit | Goodput, % of ideal | Worst case | Paused | Bad seconds |
| --- | --- | --- | --- | --- | --- | --- |
| fixed 2 dB margin | 0.00% to 26.49% | 63% | 83.3 | 70.5 | 1.5% | 14.14% |
| limit per slot | 0.00% to 14.33% | 65% | 86.1 | 52.1 | 4.4% | 3.58% |
| outer loop | 0.00% to 8.84% | 98% | 79.8 | 2.8 | 8.1% | 1.73% |
| eased outer loop | 0.00% to 8.19% | 79% | 82.7 | 37.8 | 4.5% | 2.28% |
| scaled margin | 0.00% to 5.89% | 99% | 80.2 | 9.5 | 10.0% | 1.75% |
| price only | 0.00% to 6.31% | 98% | 83.4 | 34.0 | 4.2% | 1.60% |
| priced | 0.00% to 6.08% | 99% | 83.2 | 33.5 | 5.1% | 1.17% |

## Neural forecaster, loss limit 1%

| Controller | Loss, lowest to highest case | Cases within the limit | Goodput, % of ideal | Worst case | Paused | Bad seconds |
| --- | --- | --- | --- | --- | --- | --- |
| fixed 2 dB margin | 0.00% to 26.49% | 43% | 83.3 | 70.5 | 1.5% | 14.14% |
| limit per slot | 0.00% to 8.46% | 52% | 79.1 | 29.6 | 8.0% | 1.65% |
| outer loop | 0.00% to 12.11% | 69% | 69.3 | 1.2 | 17.1% | 0.31% |
| eased outer loop | 0.00% to 4.75% | 57% | 75.4 | 11.1 | 9.7% | 0.50% |
| scaled margin | 0.00% to 4.85% | 75% | 73.5 | 1.8 | 16.8% | 0.38% |
| price only | 0.00% to 4.45% | 67% | 76.4 | 20.9 | 7.2% | 0.70% |
| priced | 0.00% to 4.33% | 79% | 76.2 | 20.8 | 8.0% | 0.61% |
