<div align="center">

# Pricing the Risk of Loss

**Adaptive modulation for free-space optical (FSO) laser links when the feedback arrives late**

![Python](https://img.shields.io/badge/python-3.11%2B-257de0) [![tests](https://github.com/mahins32/fso-risk-controlled-modulation/actions/workflows/tests.yml/badge.svg)](https://github.com/mahins32/fso-risk-controlled-modulation/actions/workflows/tests.yml) ![PyTorch](https://img.shields.io/badge/forecaster-PyTorch%20GRU-d9601a) ![Data](https://img.shields.io/badge/data-7%20measured%20records-1b8a6b) ![License](https://img.shields.io/badge/code-MIT-666666)

[Report (PDF)](report/risk_controlled_modulation_report.pdf) · [Word](report/risk_controlled_modulation_report.docx) · [Results](results/summary.md) · [Quick start](#quick-start)

</div>

Turbulence makes the power of a laser link rise and fall within milliseconds. The transmitter can switch between fast and robust modes, but it only knows the power from 20 to 200 ms ago. This project gives it a simple instruction, "lose at most 5% of what you send, and carry as much as you can", and tests how well that can be followed on seven measured links.

![System model: late feedback, forecaster, price loop and honesty loop, DVB-S2 modes and training data](figures/system_model.png)

## The idea

Each mode has a rate `R` and a forecast loss `p`. Every slot sends the mode with the highest value

```
R * (1 - p) - price * (p - limit)
```

and pauses if nothing is above zero. Two small loops learn from the late feedback:

- **Price loop.** The price rises when more is lost than the limit allows and falls to zero otherwise. The limit is a ceiling, so a calm link is never pushed to lose data.
- **Honesty loop.** If more is lost than the forecast promised, the forecast is shifted to the careful side.

The final price also gives a ceiling on the loss that holds for any sequence of fades. The [report](report/risk_controlled_modulation_report.pdf) has the equations and both proofs.

## Main results

224 test cases per limit: 7 records, 4 delays, 4 signal levels and 2 training sources. Goodput is a share of what a controller that knows the future would deliver.

| Controller | Kept the 5% limit | Goodput | Kept the 1% limit | Goodput |
| --- | --- | --- | --- | --- |
| Fixed 2 dB margin | 62% | 83.2% | 43% | 83.2% |
| Limit on every slot | 64% | 85.7% | 51% | 78.7% |
| Outer loop, as in 5G | 98% | 79.6% | 67% | 68.8% |
| Outer loop, eased during pauses | 79% | 82.5% | 56% | 75.2% |
| **Price and honesty loops** | **99%** | **83.0%** | **79%** | **75.9%** |

![Goodput against the share of cases that kept the limit](figures/tradeoff.png)

- **One setting fits all links.** The same two step sizes, chosen on simulated links, are used for every record, delay and limit.
- **Late feedback hurts less.** From 20 to 200 ms, the outer loop falls from 86% to 72% of the ideal, the priced controller from 87% to 80%.
- **Calm links stop wasting data.** At the 5% limit, average loss on the three calm records is 1.1% instead of 4.2%, with more goodput.
- **A wrong power report is survivable.** With reports 2 dB too high, the price loop alone loses up to 37%. With the honesty loop the highest loss is 8.7%.
- **What did not work.** The 1% limit is never kept in the heated chamber, where fades reach 36 dB. The neural forecaster gains only 0.3 points over a linear one.

![Twelve seconds of a chamber run with the outer loop and the priced controller](figures/example.png)

## Quick start

```bash
git clone https://github.com/mahins32/fso-risk-controlled-modulation.git
cd fso-risk-controlled-modulation
pip install -r requirements.txt

python -m pytest                      # 24 tests, about 20 seconds
python run_experiments.py --quick     # two records, a few seconds
python run_experiments.py             # everything in the report, about 25 minutes
python run_stress.py                  # noisy and wrong power reports, about a minute
python check_guarantees.py            # both guarantees on the measured links
python summarize.py                   # tables
python make_figures.py                # figures
```

No GPU is needed, and one is used if PyTorch finds it. Two jobs run at a time by default. Use `--jobs 1` on a small laptop. An interrupted run continues where it stopped.

`python choose_settings.py` repeats the choice of step sizes on simulated links (about 9 minutes).

## Repository

| Path | Contents |
| --- | --- |
| `riskamc/modes.py` | The 28 modes of DVB-S2 with rate and required SNR |
| `riskamc/channel.py` | Gamma-Gamma fading simulator |
| `riskamc/data.py` | Records, time splits, windows with delay, training sources |
| `riskamc/forecast.py` | Linear and neural (GRU) forecasters of the loss probability |
| `riskamc/control.py` | All controllers, the closed loop and the scores |
| `tests/` | Checks for data leaks, for use of future values, and for both guarantees |
| `results/cases.csv` | One line per case. `all_runs.csv` has every training run |
| `figures/system_model.drawio` | Editable diagram, opens in [draw.io](https://app.diagrams.net) |

## Data

The fading is measured, the modem is simulated on top of it. The seven records come from three public datasets under CC BY 4.0 ([details and credits](data/README.md)): two outdoor sites (42 m in Aveiro, 500 m in Athens) and a laboratory chamber with fans and heaters. Forecasters never see the site they are tested on.

## Limits

- A code is assumed to fail exactly below the threshold in the standard. Loss of lock in deep fades is not modelled.
- Strong turbulence was measured only in one laboratory chamber.
- The controller took shape while looking at trial runs on five of the seven records. The step sizes were chosen on simulation alone.
- Prices for long-run limits and online risk control are known ideas. To our knowledge, applying them to modulation on measured optical fading with late feedback is new.

## Author

Saiful Mahin, undergraduate student, Department of Electrical and Electronic Engineering, University of Asia Pacific, Dhaka, Bangladesh.

Earlier project in this series: [Safe Power Floors for Laser Links](https://github.com/mahins32/fso-safe-power-floor).

## Citation

```bibtex
@techreport{mahin2026pricingrisk,
  author = {Saiful Mahin},
  title  = {Pricing the Risk of Loss: Adaptive Modulation for Laser Links with Late Feedback},
  year   = {2026},
  month  = {December},
  type   = {Technical report},
  url    = {https://github.com/mahins32/fso-risk-controlled-modulation}
}
```

Code is released under the [MIT License](LICENSE). The recordings keep their CC BY 4.0 licence. Built with the help of Claude (Anthropic).
