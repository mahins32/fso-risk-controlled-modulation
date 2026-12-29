---
title: "Pricing the Risk of Loss: Adaptive Modulation for Laser Links with Late Feedback"
author:
  - Saiful Mahin
  - Undergraduate student, Department of Electrical and Electronic Engineering, University of Asia Pacific, Dhaka, Bangladesh
date: Technical report, 29 December 2026
---

::: {custom-style="Abstract"}
**Abstract.** A laser link through the air can change its modulation and coding as the received power fades, but its choice always rests on a report that is already old. Mobile networks handle this with an outer loop that steers the losses to a target. On a calm optical link such a loop loses data for no reason, and with late feedback it reacts to fades that are over. We put a price on the risk of loss instead. Each slot of 20 ms uses the mode with the best rate after paying for its forecast loss. The price rises when the link loses more than allowed and falls to zero otherwise, and a second loop corrects the forecast when it promises too much. The final price gives a ceiling on the loss that holds for any sequence of fades. We test the method on seven measured optical records from three sites, with the modes of the DVB-S2 standard and delays from 20 to 200 ms. With one setting for all links it keeps a 5% limit in 99% of 224 cases and delivers 83.0% of the goodput of a controller that knows the future. The usual outer loop delivers 79.6%, and a stronger version that we added reaches 82.5% but breaks the limit in 21% of the cases. A 1% limit is kept in 79% of the cases and never in the heated chamber with the deepest fades. Code, processed records and all results are in the project repository.
:::

# 1 Introduction

A free-space optical (FSO) link sends data through open air on a laser beam. Turbulence makes the received power rise and fall within milliseconds [1]. A link can live with this by changing its modulation and coding: a fast mode while the power is high, a slow and robust one while it is low, and a pause when nothing would get through. This is adaptive modulation and coding.

The transmitter has to choose before it knows. The receiver measures the power and reports it back, and by the time the report arrives and the next block leaves, the air has changed. In this report the gap is 20 to 200 ms. Every choice is therefore a bet, and a link needs a rule for how much it may lose. A user would like to say "lose at most 5% of what you send, and carry as much as you can".

Mobile networks solve a similar problem with an outer loop [2]. It keeps a margin in decibels, raises it after a loss and lowers it a little after every success, so that the losses settle at the chosen rate. This works, but it treats the limit as a target. On a calm link that could run without loss, the outer loop keeps lowering its margin until it loses 5%. When feedback is late, it also reacts to fades that are already over.

We propose to treat risk as something that has a price. Each mode has a rate and a forecast probability of loss. The transmitter picks the mode with the best rate after paying for its risk. The price rises when the link loses more than allowed and falls otherwise, down to zero. On a calm link the price stays at zero and nothing is lost needlessly. On a rough link the price is high and only good bets are taken. A second small loop checks whether the forecast itself is honest.

The report makes four contributions.

1. A controller with a limit instead of a target. It needs one price and one shift per link, and the same two step sizes were used for every link, delay and limit.
2. Two guarantees that hold for any sequence of fades, with late feedback. The first turns the final price into a ceiling on the loss, which the link can compute while it runs. The second shows how the excess over the limit shrinks with time when the forecast is honest.
3. A test on measured optical fading. Seven public records from three sites, modes from the DVB-S2 standard, delays from 20 to 200 ms and four average signal levels give 224 cases for each limit. The forecasters never see the target site.
4. A look at what does not work. The report includes a stronger version of the outer loop than the usual one, the parts of our controller on their own, and the cases where the limit is broken.

The ingredients are known. Prices for long-run constraints come from online optimisation [3], and correcting decisions by their past loss is the idea of conformal decision theory [4]. We found no earlier work that applies an online loss limit to modulation on measured optical fading, or that separates the price of risk from the honesty of the forecast in link adaptation.

# 2 Closest earlier work

Table 1 lists the nearest works. On the optical side, Guiomar et al. [5] adapt the rate of a real 55 m link with a fixed margin of 2 dB. Galijasevic et al. [6] study delays of up to 4 ms for adaptive coding on a simulated fading channel and predict the fade linearly. Xiao et al. [7] choose transmission settings for coherent links from a physical model, also in simulation. An open-source package by Acharya [8] compares predictors and margins under delay on simulated optical fading, together with an upper bound that knows the future. None of these limits the loss online.

On the radio side the limit is central. Minotti et al. [9] and Batra et al. [10] move the error rate of a predicted mode to a target with conformal methods. Wang et al. [11] train a policy with a Lagrangian price on errors, which is close in spirit to ours, but the price is learned during training in simulation and is not updated on the running link. The bandit method in [12] weighs rate against the chance of success and has no error limit.

::: {custom-style="Table Caption"}
Table 1. The closest works and what they do about loss. Entries for [7], [10] and [11] are based on their abstracts or summaries.
:::

| Work | Channel | Loss limit | Late feedback |
|:----------------------|:-------------------------|:------------------------------|:--------------------|
| Guiomar et al. [5] | optical, measured, 55 m | fixed 2 dB margin | not studied |
| Galijasevic et al. [6] | optical, simulated | fixed margin | up to 4 ms |
| Xiao et al. [7] | optical, simulated | none online | not stated |
| Acharya [8] | optical, simulated | none | 0 to 40 ms |
| Minotti et al. [9] | 5G radio, real traces, losses from a model | target, online | not studied |
| Batra et al. [10] | radio, standard models | target, online | not stated |
| Wang et al. [11] | radio, simulated | price, set in training | not stated |
| This report | optical, measured, three sites | price and honesty loops, online | 20 to 200 ms |

# 3 System model

Figure 1 shows the link, the controller, the modes and the training data.

## 3.1 Slots, power and SNR

Time is divided into slots of 20 ms. The records give the received optical power every millisecond, or every 10 ms at the 500 m site. Let $y_n(t)$ be the power inside slot $n$, in dB relative to the long-run mean, and $x_n$ the mean power of the slot. We assume a coherent receiver whose noise does not depend on the received power, so that the signal-to-noise ratio (SNR) in dB follows the optical power:

EQ $\gamma_n(t)=\gamma_0+y_n(t)$

The average SNR $\gamma_0$ stands for everything that is constant in a link, such as laser power, distance and symbol rate. We test 6, 10, 14 and 18 dB.

## 3.2 Modes and loss

The modes are those of the DVB-S2 standard [13], which combines QPSK, 8PSK, 16APSK and 32APSK with codes of different strength. Mode $m$ carries $R_m$ bit/s/Hz and needs an SNR of $\Gamma_m$. The standard lists 28 modes. Six of them are slower than another mode that needs no more SNR, so 22 remain, from QPSK 1/4 (0.49 bit/s/Hz at −2.35 dB) to 32APSK 9/10 (4.45 bit/s/Hz at 16.05 dB).

The loss of mode $m$ in slot $n$ is the share of the slot during which the SNR was too low,

EQ $\ell_n(m)=\dfrac{1}{K}\displaystyle\sum_{t=1}^{K}\mathbf{1}\left[\gamma_n(t)<\Gamma_m\right]$

with $K=20$ samples per slot, or 2 at the 500 m site. A slot with mode $m$ delivers $R_m\,(1-\ell_n(m))$. This treats the code as an ideal switch at its threshold. Over a slot of 20 ms, which holds many code blocks at optical symbol rates, the approximation is reasonable.

![Figure 1. System model. (a) The transmitter plans a slot with reports that are *d* slots old. (b) A forecaster turns the last 32 reports into a probability of loss for each mode. The mode with the highest value is sent. Late feedback moves the price of risk and corrects the forecast. The strip shows 1.6 s of a real run in the chamber. (c) The four modulation formats and their modes. (d) The two sources of training data.](figures/system_model.png){width=16.5cm}

## 3.3 Late feedback

When the transmitter chooses the mode of slot $n+d$, it knows the powers $x_n, x_{n-1},\dots$ and the losses up to slot $n$. The delay $d$ is 1, 2, 5 or 10 slots. It covers the return path, the processing and any wait before the block is sent.

The goal is to deliver as much as possible while the average loss over the slots that were sent stays within a limit $\delta$:

EQ $\text{max}\ \displaystyle\sum_{n\in S}R_{m_n}\left(1-\ell_n\right)\quad\text{subject to}\quad\dfrac{1}{|S|}\displaystyle\sum_{n\in S}\ell_n\le\delta$

Here $S$ is the set of slots that were not paused. Paused slots carry nothing and do not dilute the loss.

# 4 Controller

## 4.1 Loss forecast

The forecaster works in units of the link's own recent variability $s_n$, the root mean square change over $d$ slots within the last 32 reports, plus 0.01 dB. It returns a centre $\hat{x}_{n+d}$ and a distribution $G$ of the scaled error. The forecast loss of mode $m$ is the probability that the power ends up below what the mode needs:

EQ $z_m=\dfrac{\Gamma_m-\gamma_0-\hat{x}_{n+d}}{s_n},\qquad p_m=0.99\,G\left(z_m+q_n\right)+0.01\left(\dfrac{1}{2}+\dfrac{\arctan (z_m+q_n)}{\pi}\right)$

The shift $q_n$ belongs to the honesty loop in Section 4.3. The last term gives 1% of the weight to a very wide distribution, so that no mode is ever declared free of risk.

Two forecasters are compared. The linear one is a ridge regression for the centre, with $G$ taken from its errors on held-out data. The neural one is a gated recurrent network [14] with 48 hidden units that outputs a mixture of three logistic distributions. It is trained on the likelihood of the observed powers with the AdamW optimiser for 8 passes over 30,000 windows, and the pass with the best score on held-out data is kept.

## 4.2 Price of risk

A simple rule would allow only modes with $p_m\le\delta$ in every slot. This is stricter than the goal in (3) and weaker at the same time. It is stricter because a slot in which a small extra risk buys a much faster mode is refused, even if the losses so far are far below the limit. It is weaker because nothing corrects the rule when the forecast is wrong.

The goal concerns a sum, so losses can be traded between slots. Attaching a price $\lambda\ge 0$ to the constraint in (3) gives the Lagrangian

EQ $\displaystyle\sum_{n\in S}\left[R_{m_n}(1-\ell_n)-\lambda\,(\ell_n-\delta)\right]$

which splits into one term per slot. With the forecast in place of the unknown loss, the value of mode $m$ is

EQ $V_m=R_m\,(1-p_m)-\lambda_n\,(p_m-\delta)$

The transmitter sends the mode with the highest value and pauses if no value is above zero. The price has the unit of a rate. At $\lambda=0$ the rule maximises the expected goodput. As the price grows, a mode with $p_m>\delta$ must earn its extra risk with extra rate.

The right price is unknown and changes with the weather, so it is learned from the losses. After the feedback of a sent slot $n$ arrives,

EQ $\lambda\leftarrow\text{max}\left(0,\ \lambda+a\left(\dfrac{\ell_n}{\delta}-1\right)\right)$

A slot without loss lowers the price by $a$. At a limit of 5%, a slot that is lost completely raises it by $19a$. The cut at zero makes the limit a ceiling: a calm link does not collect credit that it could waste later, and it is never pushed to lose more.

## 4.3 Honesty of the forecast

A price cannot repair a forecast that claims there is no risk. If $p_m$ is close to zero for a mode that keeps failing, any price is multiplied by almost nothing. The second loop therefore compares what was promised with what happened. Let $\hat{p}_n$ be the forecast loss of the mode that was sent. After the feedback,

EQ $q\leftarrow q+b\left(\ell_n-\hat{p}_n\right)$

A positive shift makes every mode look riskier. While the link pauses, the most robust mode takes the place of the sent one. The report of the received power still shows whether that mode would have failed, so the loop keeps learning and the link cannot lock itself into a pause.

The two loops answer different questions. The honesty loop asks whether the forecast is true, and the price loop asks whether the limit is kept. An honest forecast can still lead to a broken limit, because (6) may accept many risky slots, and a kept limit says nothing about the forecast.

## 4.4 What can be promised

The first result needs no assumption about the fading or the forecast.

**Proposition 1.** Let $N_S$ be the number of sent slots whose feedback has arrived, and let $\lambda_{\text{end}}$ be the current price, starting from zero. Then

EQ $\dfrac{1}{N_S}\displaystyle\sum_{n\in S}\ell_n\ \le\ \delta\left(1+\dfrac{\lambda_{\text{end}}}{a\,N_S}\right)$

*Proof.* The cut at zero in (7) can only raise the price, so each update increases it by at least $a(\ell_n/\delta-1)$. Adding all updates gives $\lambda_{\text{end}}\ge a\sum_{n\in S}(\ell_n/\delta-1)$, and rearranging gives (9). ∎

The transmitter knows every number on the right side. It can therefore state at any moment how much it has lost at most, and it has kept its limit whenever the price is back at zero. The same argument for (8) shows that promised and actual losses agree on average, up to $q_{\text{end}}/(bN)$, over all $N$ slots.

The second result says how large the price can become.

**Proposition 2.** Let $N$ be the number of slots whose feedback has arrived, $R_{\text{max}}$ the highest rate, $g=a/\delta$, and $\lambda_{(n)}$ the price at which slot $n$ was planned. Define $H=\sum_{n\in S}\lambda_{(n)}\,(\ell_n-\hat{p}_n)$. Then

EQ $\lambda_{\text{end}}^2\ \le\ N\,(1+2d)\,g^2+2g\,\left(N R_{\text{max}}+H\right)$

*Proof.* One update changes the price by at most $g$. Squaring (7) gives an increase of $\lambda^2$ of at most $2\lambda\,g\,(\ell_n-\delta)+g^2$. Fewer than $d$ updates lie between planning slot $n$ and hearing its loss, so $\lambda\le\lambda_{(n)}+dg$, and also $\lambda\ge\lambda_{(n)}-dg$. Replacing $\lambda$ by $\lambda_{(n)}$ costs at most $2dg^2$. A slot is sent only if its value is positive, so $\lambda_{(n)}(\hat{p}_n-\delta)<R_{m_n}(1-\hat{p}_n)\le R_{\text{max}}$, and therefore $\lambda_{(n)}(\ell_n-\delta)\le R_{\text{max}}+\lambda_{(n)}(\ell_n-\hat{p}_n)$. Adding over all slots gives (10). ∎

The term $H$ measures how much the forecast underestimates losses, weighted by the price. If the forecast is honest in this sense, $H\le 0$, the price grows no faster than $\sqrt{N}$. With (9), the excess over the limit then shrinks like $1/\sqrt{N}$ as long as a fixed share of the slots is sent. The delay enters only as $\sqrt{1+2d}$. If the forecast is systematically too optimistic when the price is high, $H$ grows with $N$ and the promise is lost. The honesty loop works against this, but it balances the errors without the weight $\lambda_{(n)}$, so it does not guarantee $H\le 0$. Section 6.5 measures both results.

# 5 Experiment

## 5.1 Measured links

Table 2 lists the records [15], [16], [17]. They are public and were made for other purposes. The outdoor links are 42 m and 500 m long. The chamber is a laboratory link through a box with fans and heaters, which produce fades of up to 36 dB. The data gives the optical power only, so the modem is simulated on top of measured fading.

::: {custom-style="Table Caption"}
Table 2. Measured records. The scintillation index is the median over blocks of 10 s. The deepest fade is taken from 20 ms means.
:::

| Record | Site | Samples per slot | Length | Scintillation index | Deepest fade |
|:------------------|:--------------------|:---------------|:---------|:--------------|:---------|
| 42 m | Aveiro, outdoor | 20 | 60 min | 0.0015 | 7 dB |
| 500 m, night | Athens, campus | 2 | 24 min | 0.0038 | 2 dB |
| 500 m, day | Athens, campus | 2 | 12 min | 0.045 | 9 dB |
| Chamber, fan | Aveiro, laboratory | 20 | 9 min | 0.0009 | 2 dB |
| Chamber, heat | Aveiro, laboratory | 20 | 20 min | 0.33 | 36 dB |
| Chamber, mixed A | Aveiro, laboratory | 20 | 13 min | 0.59 | 32 dB |
| Chamber, mixed B | Aveiro, laboratory | 20 | 8 min | 0.27 | 24 dB |

Only the last 40% of each record is used for testing. The first 60% serves as training data for the other sites. A forecaster for one site is never trained on that site, and all four chamber runs count as one site.

## 5.2 Training on simulated links

The second training source is simulation alone. The fading follows the Gamma-Gamma model [18], in which the power is the product of two independent Gamma variables for large and small eddies. Their shapes follow from the turbulence strength

EQ $\sigma_R^2=1.23\,C_n^2\,k^{7/6}L^{11/6}$

with the wave number $k=2\pi/\lambda_0$ at the wavelength $\lambda_0=1550$ nm. The speed of the fading follows from the time $\sqrt{\lambda_0 L}/v$ that the wind needs to carry a small eddy across the beam. Forty links of one minute are drawn with $L$ from 40 to 1000 m, wind speeds $v$ from 1 to 8 m/s and $C_n^2$ from 10^−15^ to 3 × 10^−13^ m^−2/3^.

## 5.3 Controllers

All controllers except the ideal use the same forecaster, so the comparison is about the decision.

Fixed margin: the fastest mode that fits under the forecast minus 2 dB, the margin of [5].

Limit per slot: the fastest mode with $p_m\le\delta$, without any feedback of losses.

Outer loop: the fastest mode that fits under the forecast minus a margin $k$ in dB, with $k\leftarrow k+c\,(\ell_n-\delta)$ after every sent slot, as in 5G [2]. The margin stands still during a pause.

Eased outer loop: the same, but a paused slot counts as a slot without loss, so the margin shrinks during a pause. We added this version during the review of our first results. The usual loop can raise its margin so far that it stops sending, and since it learns only from sent slots, it then needs a rise in power to recover. Comparing only with that version would have flattered our method.

Scaled margin: the outer loop with the margin in units of $s_n$ instead of dB.

Price only: our controller without the honesty loop ($b=0$).

Ideal: knows every coming slot and picks the mode that delivers the most. It gives the scale for all goodput numbers.

All step sizes were chosen on 32 simulated links that no forecaster had seen. The outer loops and the scaled margin were allowed their best step for each delay. Our controller got a single pair for everything, $a=0.1$ and $b=0.03$. As a further check we report the best outer loop in hindsight: for each single case, the better of the two kinds with the best of five steps, chosen with knowledge of the test result.

## 5.4 Scores

Seven records, two training sources, four delays and four average SNRs give 224 cases per limit. We test limits of 5% and 1%. For each case we report the loss over the sent slots, the goodput as a share of the ideal, the share of paused slots, and the share of bad seconds. A bad second loses more than 20% of what it sent. A case counts as within the limit if its loss is at most 10% above it, for example 5.5% for a limit of 5%, because the limit is a long-run average and the records are short. The neural forecaster is trained three times with different seeds, and the scores are averaged. Unless stated otherwise, results use the linear forecaster.

The cases are not independent. They come from seven records, and the averages describe these records, not all optical links. For this reason the report shows every record separately and makes no claim of statistical significance.

# 6 Results

## 6.1 Goodput and the limit together

A controller is good if it carries much and keeps the limit. Figure 2 and Table 3 show both. Our controller kept the 5% limit in 99% of the cases and delivered 83.0% of the ideal goodput. The usual outer loop kept the limit almost as often (98%) and delivered 79.6%. At the 1% limit the difference is larger: 75.9% of the ideal against 68.8%, with 79% of the cases within the limit against 67%.

![Figure 2. Goodput against the share of cases that kept the limit. Up and to the right is better.](figures/tradeoff.png){width=16cm}

::: {custom-style="Table Caption"}
Table 3. All 224 cases per limit, linear forecaster. Goodput is in % of the ideal, averaged over the cases. A bad second loses more than 20% of what it sent.
:::

| Controller | 5%: highest loss | Within limit | Goodput | Bad seconds | 1%: highest loss | Within limit | Goodput | Bad seconds |
|:---------------------|:---------|:--------|:---------|:---------|:---------|:--------|:---------|:---------|
| Fixed 2 dB margin | 26.5% | 62% | 83.2 | 14.2% | 26.5% | 43% | 83.2 | 14.2% |
| Limit per slot | 14.0% | 64% | 85.7 | 3.6% | 8.5% | 51% | 78.7 | 1.7% |
| Outer loop | 9.7% | 98% | 79.6 | 1.8% | 12.1% | 67% | 68.8 | 0.3% |
| Eased outer loop | 8.3% | 79% | 82.5 | 2.3% | 4.8% | 56% | 75.2 | 0.5% |
| Scaled margin | 5.9% | 99% | 80.0 | 1.8% | 5.1% | 75% | 73.3 | 0.4% |
| Price only | 6.3% | 98% | 83.1 | 1.7% | 4.5% | 65% | 75.9 | 0.7% |
| **Price and honesty loops** | 6.0% | 99% | 83.0 | 1.2% | 4.4% | 79% | 75.9 | 0.7% |
| Best outer loop in hindsight | 5.7% | 99% | 81.6 | 2.7% | 4.8% | 85% | 72.1 | 0.3% |

The eased outer loop is the stronger rival. It delivers nearly the same goodput as our controller, 82.5% and 75.2%. It pays with broken limits. Because every pause counts as a success, it sends more than the limit on sent data allows, and it stays within the limit in only 79% and 56% of the cases. The highest loss is 8.3% where 5% was allowed.

Even the best outer loop in hindsight, which knows the best kind and step for every case, reaches 81.6% and 72.1% of the ideal. It is within the limit in 99% of the cases at 5%, like ours, and in 85% at 1%, which is more than ours.

The two rules without feedback deliver a lot and break the promise often. The limit per slot reaches a loss of 14%, and the fixed margin 26%.

## 6.2 A ceiling helps calm links

Figure 3 shows every record. On the three calm ones (42 m, 500 m night and the chamber with fans only), the outer loops lose 4.2% on average at the 5% limit, simply because they are allowed to. Our controller loses 1.1% and delivers more, 97.7% of the ideal against 94.1%. The price is zero most of the time there, and the controller takes a risk only when the extra rate is worth it.

The rough links tell a mixed story. In the two mixed chamber runs our controller delivers 73% and 82% of the ideal at the 5% limit, against 64% and 80% for the outer loop, and also loses less. On the 500 m link by day the outer loop is slightly better, with 82.3% against 81.5%. In the heated chamber the eased loop carries more than ours, 55.5% against 51.4%, with a loss of 6.2%.

The 1% limit is not kept in the heated chamber. All 32 cases of our controller exceed it there, with an average of 2.2% and a highest value of 4.4%. The outer loops fail in all 32 cases as well. This record has fades of up to 36 dB, and a report that is 20 to 200 ms old does not show all of them coming. Across all records, 48 of 224 cases of our controller are above the 1% limit, compared with 73 for the outer loop and 98 for the eased one.

![Figure 3. Loss and goodput for every record. Points are averages over delays, average SNRs and training sources, bars the range. The dashed line is the limit.](figures/records.png){width=16.5cm}

## 6.3 Late feedback

Figure 4 shows the effect of the delay. From 20 to 200 ms, the outer loop falls from 86.0% to 71.6% of the ideal at the 5% limit. Our controller falls from 87.0% to 79.6%. A late outer loop keeps raising its margin for losses that belong to one and the same fade, and then has to walk back slowly. The price loop hears the same late losses. A high price, however, only rules out risky modes, and a robust mode in a good moment passes at almost any price.

Figure 5 shows 12 s from a chamber run at a delay of 100 ms. Both controllers are caught by the first fade. The price jumps to about 25 bit/s/Hz and falls at a constant speed afterwards.

![Figure 4. Goodput for each feedback delay. Dashed lines mark controllers that break the limit in more than 20% of the cases at both limits.](figures/delay.png){width=16cm}

![Figure 5. Twelve seconds of the mixed chamber run B with an average SNR of 14 dB, a delay of 100 ms and a limit of 5%. Red marks slots that lost more than 20%. (c) The price during (b).](figures/example.png){width=16cm}

The step sizes matter less for our controller than for the outer loops (Figure 6). At a delay of 200 ms, an outer loop with a step of 1 dB, a fair choice at 20 ms, delivers 41% of the ideal. For our controller, changing $a$ by a factor of three in either direction moves the average goodput by less than 2 points. It does move the losses: with $a=0.03$ only 63% of the cases stay within the 1% limit, and with $a=0.3$ it is 84%, at the cost of 1.6 points of goodput.

![Figure 6. Effect of the step size, averaged over both limits. The value used for our controller is *a* = 0.1.](figures/steps.png){width=16.5cm}

## 6.4 What each part adds

The honesty loop does not raise the goodput. With the price loop alone the averages are practically the same. What it changes is the risk. Cases within the 1% limit rise from 65% to 79%, and bad seconds at the 5% limit fall from 1.7% to 1.2%.

Its real use shows when the forecast is wrong. Table 4 adds errors to the power reports while the losses stay true, as they would with a badly calibrated detector. If the reports are 2 dB too high, the price loop alone loses up to 37% at a limit of 5%. With the honesty loop the highest loss is 8.7%. Random noise of 0.3 dB hardly matters. The outer loops handle a constant error better than we do, since their margin absorbs any constant shift in dB. The honesty loop works in units of $s_n$ and absorbs it only in part.

::: {custom-style="Table Caption"}
Table 4. Errors in the power report. Highest loss over 28 cases / average goodput in % of the ideal. Limit 5%, delay 100 ms, linear forecaster learned from simulation.
:::

| Error in the report | Outer loop | Eased outer loop | Price only | Price and honesty loops |
|:----------------------|:----------------|:----------------|:----------------|:------------------|
| None | 5.2% / 77.8 | 7.5% / 81.1 | 5.7% / 81.4 | 5.4% / 81.2 |
| Noise of 0.3 dB | 5.2% / 77.9 | 7.5% / 81.1 | 5.7% / 80.9 | 5.4% / 81.2 |
| 1 dB too high | 5.3% / 77.8 | 7.5% / 81.0 | 17.9% / 79.4 | 5.7% / 79.9 |
| 2 dB too high | 5.3% / 77.7 | 7.5% / 81.1 | 37.4% / 76.5 | 8.7% / 77.3 |
| 2 dB too low | 5.2% / 77.7 | 7.4% / 81.0 | 5.1% / 71.5 | 5.1% / 78.2 |

The neural forecaster adds 0.3 points of goodput at both limits and does not change any conclusion. Training on other sites and on random simulation gives the same goodput within 0.2 points. A forecaster that has never seen a measured link is therefore good enough here, as long as the two loops can correct it.

## 6.5 The guarantees in numbers

The ceiling of Proposition 1 held in every case, as it must. In 47% of the cases at the 5% limit and 28% at the 1% limit the final price was zero, so the link could certify that its limit was kept. The highest ceiling was 6.0% for a limit of 5% and 4.4% for a limit of 1%, both in the heated chamber. There the ceiling and the true loss were equal to two decimals, because the price never returned to zero.

Proposition 2 is looser. For a delay of 100 ms and training on simulation, inserting the measured $H$ turns (10) into an upper bound of 6.5% to 9.6% for a limit of 5%, and of 2.3% to 6.7% for a limit of 1%. The bounds are far from tight, but they are not empty. The term $H$ explains the failure in the heated chamber. At the 1% limit it is 2.8 to 5.3 times as large as $N R_{\text{max}}$ there, while it is at most 0.8 times as large on every other record. The forecast is too optimistic exactly when the price is high.

# 7 Discussion

A link operator who wants one setting for calm and rough days gets the best compromise from the priced controller. It needs a table of modes, 32 past power values, two stored numbers and a linear forecast. If the operator cares only about goodput and can live with a loss somewhat above the limit, an outer loop that relaxes during pauses is simpler and nearly as good. The usual outer loop, which freezes during pauses, is a poor choice for late feedback.

The study has limits.

The fading is measured, but the modem is not. We used the thresholds of the standard over a clean channel and assumed that a code fails exactly below its threshold. Real receivers need extra SNR, lose lock in deep fades and take time to recover it. The mapping from optical power to SNR holds for a coherent receiver with constant noise and would be different for direct detection.

The shape of the controller was developed while looking at trial runs on five of the seven records, and only the step sizes were chosen on simulation alone. The results for these five, 500 m by day and the four chamber runs, are therefore not fully independent of the design. The eased outer loop was added after the first full run, in favour of the baseline.

Seven records from three sites are few, and strong turbulence was measured only in one laboratory chamber. Long outdoor links, fog and rain are untested. The feedback is assumed to arrive always and in order.

The proof of Proposition 2 points to the next improvement. An honesty loop that weights its errors with the price would work on $H$ directly. In early trials a faster honesty loop cost goodput, so the step would need care.

# 8 Conclusion

Putting a price on the risk of loss lets one controller serve calm and rough laser links. On seven measured records it kept a 5% loss limit in 99% of the cases and delivered 83% of what a controller that knows the future would deliver, without any setting for the individual link. Its advantage over the usual outer loop grows with the delay of the feedback. The final price tells the link how far its promise can be trusted. A limit of 1% in strong turbulence remains out of reach when the only information is an old power report.

# Data and code

The repository https://github.com/mahins32/fso-risk-controlled-modulation contains the code, tests, processed records and all results. The measured data belongs to its authors [15], [16], [17] and is shared under the CC BY 4.0 licence.

# Acknowledgment

The code, experiments and text were prepared with the help of the AI assistant Claude (Anthropic) under the author's direction.

# References

::: {custom-style="Reference"}
[1] M. A. Khalighi and M. Uysal, "Survey on free space optical communication: A communication theory perspective," IEEE Commun. Surveys Tuts., vol. 16, no. 4, pp. 2231-2258, 2014, doi: 10.1109/COMST.2014.2329501.

[2] F. Blanquez-Casado, G. Gomez, M. C. Aguayo-Torres, and J. T. Entrambasaguas, "eOLLA: An enhanced outer loop link adaptation for cellular networks," EURASIP J. Wireless Commun. Netw., vol. 2016, art. 20, 2016, doi: 10.1186/s13638-016-0518-3.

[3] M. Mahdavi, R. Jin, and T. Yang, "Trading regret for efficiency: Online convex optimization with long term constraints," J. Mach. Learn. Res., vol. 13, no. 81, pp. 2503-2528, 2012.

[4] J. Lekeufack, A. N. Angelopoulos, A. Bajcsy, M. I. Jordan, and J. Malik, "Conformal decision theory: Safe autonomous decisions from imperfect predictions," in Proc. IEEE ICRA, 2024, pp. 11668-11675, doi: 10.1109/ICRA57147.2024.10610041.

[5] F. P. Guiomar et al., "High-capacity and rain-resilient free-space optics link enabled by time-adaptive probabilistic shaping," in Proc. ECOC, 2019, doi: 10.1049/cp.2019.0864. Preprint: arXiv:1907.12120.

[6] S. Galijasevic, J. Luo, D. Divsalar, and R. Wesel, "Effect of feedback delay on adaptive LDPC coding in a fading free-space optical channel," in Proc. IEEE ICC, 2024, pp. 2420-2426, doi: 10.1109/ICC51166.2024.10622619.

[7] S. Xiao, B. Li, X. Liu, R. Zhang, B. Zhang, and K. Xie, "Physics-informed adaptive transmission for coherent free-space optical communications: Multi-dimensional amplitude-phase statistics," Opt. Express, vol. 34, no. 14, p. 26128, 2026, doi: 10.1364/OE.595557.

[8] O. Acharya, "acmpilot: Adaptive coding and modulation on an optical link under feedback delay," software, GitHub, 2026. https://github.com/OmAcharya-avtr/acmpilot

[9] E. Minotti, G. Dong, and G. Koudouridis, "Adaptive conformal prediction for 5G link adaptation under distribution shift," in Proc. Mach. Learn. Res., vol. 329, pp. 1049-1052, 2026.

[10] S. Batra et al., "Distribution-free adaptive modulation and coding via online conformal inference under non-stationary fading," in AI4NextG Workshop at ICML, 2026.

[11] R. Wang, L. Zhang, Q. Liu, and K. Yang, "LOLLA: Deep reinforcement learning for closed-loop link adaptation towards a GPU-accelerated AI-RAN," arXiv:2606.23110, 2026.

[12] V. Saxena, H. Tullberg, and J. Jaldén, "Reinforcement learning for efficient and tuning-free link adaptation," arXiv:2010.08651, 2020.

[13] ETSI, "Digital Video Broadcasting (DVB); Second generation framing structure, channel coding and modulation systems for broadcasting, interactive services, news gathering and other broadband satellite applications; Part 1: DVB-S2," EN 302 307-1.

[14] K. Cho et al., "Learning phrase representations using RNN encoder-decoder for statistical machine translation," in Proc. EMNLP, 2014, pp. 1724-1734, doi: 10.3115/v1/D14-1179.

[15] F. P. Guiomar, M. A. Fernandes, J. L. Nascimento, and P. P. Monteiro, "800G coherent FSO demonstration: Datasets and post-processing routines," Zenodo, 2022, doi: 10.5281/zenodo.5819082.

[16] P. Kourelias et al., "DS3 intra-campus and inter-campus FSO links characterization campaign for polarization-encoded QKD, LAIQA WP8, v1.0," Zenodo, 2025, doi: 10.5281/zenodo.15776230.

[17] V. F. Correia, "Atmospheric chamber tests," Zenodo, 2022, doi: 10.5281/zenodo.7351605.

[18] M. A. Al-Habash, L. C. Andrews, and R. L. Phillips, "Mathematical model for the irradiance probability density function of a laser beam propagating through turbulent media," Opt. Eng., vol. 40, no. 8, pp. 1554-1562, 2001.
:::
