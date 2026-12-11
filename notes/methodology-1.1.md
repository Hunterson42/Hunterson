# Methodology 1.1: families of checkpoints

*Announced on 11 December 2026 under section 12 of the methodology. If adopted after comment, it takes effect on Monday 11 January 2027. Until then version 1.0 is in force, and every figure is made under it.*

Model makers now release routine updates to a model every few weeks, at the same price and with the same design. Under version 1.0 each update is a new model: to become the reference it must lead the current one on 20 census days in a row, and then be published beside it for 30 assessment days, about ten weeks in all. Version 1.1 treats such updates as one product, a family. Each provider is bought on the newest member of the family it sells, and an update that meets the conditions below needs no change of reference, no parallel period and no conversion ratio.

## The change

In section 4.5, the paragraph that begins "A new release of the same model" is replaced by these:

> **Families of checkpoints.** A lab's updates to a model can form a family: checkpoints from the same lab with the same architecture, as published in the model's configuration, the same tokenizer and the same published precision, released by the lab as updates, and listed by the lab itself at the same price as the family's newest checkpoint on the day before. The lab's price is read from its own listing on the venue or, if it has none there, from its own published price list; a lab with no price of its own cannot form a family. A checkpoint that meets every condition joins the family on the day it is first listed. One that fails any is a new model, and can become the reference only under the rules above.
>
> Where the reference belongs to a family, each provider is bought on the newest member of the family that it lists at an accepted precision in the window's listing. A provider whose newest member fails a test that day is excluded; it is not tested again on an older member. Reliability is counted for each provider across the family: a window counts if the provider completed requests on the member it was bought on that day. The test of the same input is applied to each member against its own panel. A provider counts once, whichever members it sells.
>
> An older member stops counting once a newer one has led it on qualifying providers for 20 census days in a row, or at once if the lab's prices for the two differ.
>
> Each day's page shows how many contributors were bought on each member, and the member each contributor was bought on. The rules above on stickiness, the parallel period and the conversion ratio apply to changes between families.

In section 4.7, the reference is named as its family, "DeepSeek V4.1-Flash, newest checkpoint each provider sells", with its members and the commit each is pinned to. Section 19 records the version.

## Why

DeepSeek released four Flash checkpoints in six months: on 23 April, 31 July, 10 September and 17 October 2026, 99, 41 and 37 days apart. A change of reference after the first publication takes about ten weeks: 20 census days in the lead, then 30 assessment days side by side. The change to DeepSeek V4.1-Flash-1017 now under way runs from its first day in the lead, 5 November, to its switch on 8 January. At the last two intervals, the next checkpoint would have arrived before such a change could finish, and the reference would have stayed a step behind what buyers use.

That gap is already visible. On 9 December buyers took 6.46 times as many tokens of 1017 as of V4.1-Flash through the venue, by its own market data, and on 10 December DeepSeek's own listing there was for 1017 alone, at $0.30 input and $1.20 output per million tokens, the price it charged for V4.1-Flash. Providers are moving with it: 11 qualified for V4.1-Flash on 10 December, against 19 for 1017.

Under the family rule the figure follows the current version as providers move to it, and each day's page shows the move. A figure cited on one member needs no conversion to the next.

## On 11 January

Under version 1.0 the parallel period ends on Thursday 7 January 2027, when the average ratio is published, and 1017 becomes the reference on Friday 8 January. The change now under way finishes under the rules it started under.

On Monday 11 January the family is V4.1-Flash and 1017. 1017 led V4.1-Flash on every census day from 5 November, so V4.1-Flash stops counting at once, and the family is 1017 alone. Because 1017's own record is long, counting reliability across the family changes nothing that day: in the backtest below the family figure equals 1017's own figure, to four decimal places, on every day from 24 November.

The next DeepSeek Flash update joins the family on the day it is first listed, if DeepSeek lists it at the same price and its architecture, tokenizer and precision are the same. Providers move to it as they list it, and each day's page shows the mix. If its price or its design differs, it is a challenger under section 4.5, as now.

## The backtest

Every window from 27 October to 10 December 2026 was worked out again under the rule, with the assessor's own tests unchanged. Only two things differ from the published assessments: the checkpoint each provider was bought on, and the reliability record, counted across the family. V4.1-Flash is retired from 24 November, the census day on which 1017 completed 20 days in the lead.

| Day | Status | V4.1-Flash, the reference | 1017, its own figure | The family | Of which bought on 1017 |
|---|---|---|---|---|---|
| 27 Oct | shadow | $0.6168 (8) | none (0) | $0.8525 (8) | 7 |
| 28 Oct | shadow | $0.8030 (12) | none (0) | $0.8829 (13) | 12 |
| 29 Oct | shadow | $0.8335 (14) | $0.5710 (5) | $0.8594 (15) | 14 |
| 30 Oct | shadow | $0.8669 (13) | $0.8125 (8) | $0.9575 (14) | 13 |
| 2 Nov | shadow | $0.9233 (12) | $0.9900 (8) | $1.0175 (14) | 13 |
| 3 Nov | published | $0.9283 (11) | $0.8169 (9) | $0.9750 (12) | 11 |
| 4 Nov | published | $0.7854 (11) | $0.9014 (11) | $0.8733 (14) | 13 |
| 5 Nov | published | $0.8241 (15) | $0.7433 (12) | $0.8454 (15) | 14 |
| 6 Nov | published | $0.8262 (15) | $0.7235 (13) | $0.8079 (16) | 15 |
| 9 Nov | published | $0.8754 (13) | $0.8400 (12) | $0.8821 (15) | 14 |
| 10 Nov | published | $0.8597 (14) | $0.8908 (15) | $0.9130 (17) | 16 |
| 11 Nov | published | $0.7796 (14) | $0.8355 (15) | $0.8577 (17) | 16 |
| 12 Nov | published | $0.8984 (13) | $0.8355 (15) | $0.8577 (17) | 16 |
| 13 Nov | published | $0.8111 (13) | $0.8355 (15) | $0.8577 (17) | 16 |
| 16 Nov | not published | none (0) | none (0) | none (0) | 0 |
| 17 Nov | published | $0.8483 (12) | $0.7724 (14) | $0.8012 (16) | 15 |
| 18 Nov | published | $0.8111 (13) | $0.6624 (16) | $0.7249 (18) | 16 |
| 19 Nov | published | $0.8111 (13) | $0.7199 (16) | $0.7709 (18) | 16 |
| 20 Nov | published | $0.7922 (14) | $0.7278 (17) | $0.7728 (19) | 17 |
| 23 Nov | published | $0.7683 (12) | $0.7466 (13) | $0.7973 (15) | 13 |
| 24 Nov | published | $0.7683 (12) | $0.7088 (14) | $0.7088 (14) | 14 |
| 25 Nov | published | $0.7583 (12) | $0.7288 (14) | $0.7288 (14) | 14 |
| 26 Nov | published | $0.7357 (13) | $0.7843 (12) | $0.7843 (12) | 12 |
| 27 Nov | published | $0.6633 (12) | $0.7472 (13) | $0.7472 (13) | 13 |
| 30 Nov | published | $0.7637 (14) | $0.7288 (14) | $0.7288 (14) | 14 |
| 1 Dec | published | $0.7283 (10) | $0.6879 (13) | $0.6879 (13) | 13 |
| 2 Dec | published | $0.8351 (11) | $0.6995 (15) | $0.6995 (15) | 15 |
| 3 Dec | published | $0.8760 (10) | $0.6337 (13) | $0.6337 (13) | 13 |
| 4 Dec | published | $0.8760 (10) | $0.6701 (13) | $0.6701 (13) | 13 |
| 7 Dec | published | $0.9012 (9) | $0.6619 (16) | $0.6619 (16) | 16 |
| 8 Dec | published | $0.9012 (9) | $0.6684 (15) | $0.6684 (15) | 15 |
| 9 Dec | published | $0.9072 (9) | $0.6394 (14) | $0.6394 (14) | 14 |
| 10 Dec | published | $0.8994 (11) | $0.6041 (16) | $0.6041 (16) | 16 |

Output prices per million tokens, with contributors in brackets. 1017's own figure was not published before 25 November, and has been published beside the reference since. 16 November had no figure under either rule: the venue refused every purchase that day.

Over the 27 days with a published reference, from 3 November:

1. **Level.** From 3 to 23 November the family figure ran 1.1 per cent above the published reference on average, from 10.6 per cent below to 11.2 per cent above. From 24 November it equals 1017's own figure every day, and so it differs from the reference by the daily ratio published in the parallel period: from 32.8 per cent below to 12.6 per cent above, and 14.2 per cent below on average. That difference is the price gap between the old checkpoint and the new one, which the reference does not show until the switch.
2. **Stability.** The family figure moved less from one published day to the next: a standard deviation of 5.6 per cent, against the reference's 7.3 per cent, and a largest move of 11.1 per cent, against 15.4 per cent.
3. **Contributors.** The family had as many contributors as the reference, or more, on 26 of the 27 days, and more on 24: from 12 to 19, against 9 to 15.
4. **Reliability has to be counted across the family.** Counted for each checkpoint separately, the figure would have been between 9 and 31 per cent lower on every day but one from 29 October to 9 November, and there would have been no figure on 27 and 28 October. A new checkpoint's first providers with a long enough record were its cheapest.

## Comments

Comments are welcome until Sunday 10 January 2027, by email to malcolm@hunterson.org. Under section 12 the comments, and the response to each, are published with the final text. A change after comment that alters how the figure is calculated would be announced again, with its own 30 days' notice.

The assessor, the tracker and the daily pages are being changed to apply the rule from 11 January, and will be tested on the windows above before then.
