# Reference selection record

Working record for choosing and monitoring the reference checkpoint for each grade. Kept in the repository so that every selection decision has a dated, public trail. Nothing here is published; the methodology is the published document.

Last updated: 15 December 2026.

---

## 1. Decisions taken

### 1.1 Grade boundary: 30B active parameters

Standard is 30 billion active parameters or fewer. Heavy is above 30 billion.

**Rationale.** Active parameters, not total, determine cost and speed, because only the active portion is used per token. The models observed cluster at 5.1B, 13B and 18B active, then jump to 32B, 40B and 49B. The line sits inside that empty band.

**Why 30 and not 32.** GLM-4.5, a previous-generation model, has exactly 32B active, and Kimi K2.6 has exactly 32B. A boundary with models sitting on it is unanswerable in argument. 30B keeps a 12B gap below and a 2B gap above.

**Review trigger.** The boundary is reviewed whenever a model appears within 20 per cent of it, that is between 24B and 36B active. Kimi K2.6 at 32B is inside that band, so the review is on the record from launch, dated before any assessment is published.

**Known soft edge.** The Qwen dense 27B models would fall in Standard on active parameters while pricing at roughly $2.50 per million, five times the Standard band. Active parameters predict the price band well but not perfectly. Not retrofitted: the rollover mechanism and its published conversion ratio exist to carry users across exactly such a step. Recorded here as a known limitation. Confirm whether these models are dense before writing it up.

### 1.2 Frontier grade: definition

Frontier comprises open-weight models at the capability edge, provisionally
those above 70 billion active parameters.

**The 70 billion floor is provisional.** It sits in the gap between DeepSeek
V4 Pro at 49B active and Qwen 3.8 at 95B, but it rests on two observations
where the 30B line rested on seven. It will be reviewed once five models sit
above it.

**What actually defines the grade is serving fragmentation, not size.** At
1.7T total, DeepSeek V4 Pro has eight providers all at fp8, because the lab
published at fp8 and everyone serves it that way. Kimi K3 at 2.8T has
seventeen providers across five tags. Size does not fragment a panel; being at
the capability edge does, because that is where providers are forced into
their own compromises to serve economically.

**Correction, 17 September.** This section previously concluded Frontier was
unpublishable because no model reached five providers at one precision. That
rested on reading the ranking page's tag split as though each tag were a
different product. Once Kimi K3's native precision was resolved to mxfp4 from
config.json, fp4 and mxfp4 became one population under rule 1.3, and K3 shows
6 qualifying providers on every day from 11 to 16 September and 7 on the 17th.
The finding was wrong and the grade has a panel.

**Frontier is nonetheless not published at launch.** See rule 1.4.

### 1.3 Precision tag equivalence

Where a lab publishes a checkpoint in exactly one quantised format, provider
tags naming the bit width without the variant are treated as that format.
Where a lab publishes in more than one format, only the exact tag qualifies.
The accepted tags for each reference are listed in the methodology and cannot
be changed without a published change note.

**Why this rule exists.** gpt-oss-120b and Kimi K3 are both published solely in
mxfp4 form, confirmed from config.json, yet most providers tag them bare fp4.
Insisting on the exact tag gave gpt-oss a panel of zero, which is absurd for a
model published in only one form. The rule is general rather than decided case
by case, and the accepted tags are published so that widening them to reach
five providers is visible.

**Observed convention.** Both OpenAI and Moonshot publish very large MoE models
as 4-bit routed experts on a bfloat16 skeleton, with attention, shared experts,
dense projections, the output head and any vision tower left unquantised. This
appears to be becoming the default release format at the top end.

**Warning on page tags.** The "8-bit precision" tag on Hugging Face is inferred
and is wrong for compressed-tensors models. It appears incorrectly on both
gpt-oss-120b and Kimi K3. config.json governs.

### 1.4 Launch threshold and maintenance floor

**Launch threshold.** A grade is published only after its reference has held at
least 10 qualifying providers for 20 consecutive assessment days.

**Maintenance floor.** Once published, the grade continues while the reference
holds at least 5. Below 5, no price is published that day and the count is
published instead, with the reason. A grade below 5 for 20 consecutive days is
withdrawn and must re-qualify at the launch threshold.

**Why two numbers.** This is the exchange convention: listing requirements are
stricter than continued listing requirements. A grade admitted at exactly the
floor is one departure from non-publication, and a grade that prints "not
published" every third week looks like a failure rather than a rule working.

**Position at 17 September.** Standard qualifies, reference at 15. Heavy
qualifies, reference at 13. Frontier does not, reference at 6 or 7.

**Consequence.** Standard and Heavy launch on 3 November. Frontier publishes a
daily qualifying count with no price until it reaches 10. The count is
published rather than withheld, because the number of providers able to agree
on how to serve a frontier open-weight model is itself a measure of how
commoditised the top of the market is.

**Amendment, 2 October: Heavy is not launched as a priced grade.** Heavy is
published at launch as a daily qualifying count with the reason, on the same
footing as Frontier. `candidates.json` marks the grade "not published" from
2 October, which moves it out of the headline figures on the site.

**Why.** The reference, GLM-5.3, has fallen from 13 qualifying providers to 11
and has been led for two consecutive days by GLM-5.2, the model it supersedes.
GLM-5.2 also led on 12 and 13 September and has tied the reference on eight
other days. A grade whose reference cannot hold a lead over its own predecessor
is not yet a settled product.

**This is a judgement, and the rule does not yet say it.** On the threshold as
written above, Heavy qualifies: its reference has held at least 11 on every one
of 22 census days. The exclusion needs a stated rule before methodology 1.0, or
it is discretion. Two wordings have been considered:

- "The reference has not declined across the qualifying window." Not usable as
  worded, because the answer depends on the day the window starts. GLM-5.3 was
  at 13 on 11 September and at 11 on 13 September.
- "No challenger has a running lead over the reference at launch." Well defined
  and readable straight from `data/track.md`, but it would also hold back
  Standard on a one day wobble, so it would need a minimum streak before it
  bites.

Open item 3 carries this.

**Consequence, replacing the one above.** Standard launches on 3 November.
Heavy and Frontier publish a daily qualifying count with no price.

### 1.5 The census is written once per day

`census.py` refuses to overwrite a day's census once written. A manual re-run
skips collection and re-runs only the analysis.

**Why.** Before this change, the folder was named for the date but its contents
were whatever the last run of the day had fetched. Between a 12:03 and a 15:47
run on 17 September, the 17 September census changed: DeepSeek V4.1-Flash went
from 8 qualifying providers to 9, Kimi K3 from 6 to 7.

Harmless in selection work and fatal once live. The assessor takes posted
prices from that day's census, and the methodology says prices are taken in a
fixed window. A later run overwriting the morning's file would mean the
published price was marked against data that did not exist at the assessment
time, and the raw data would no longer support the number.

Re-analysing is free. Re-collecting is not.

### 1.6 Reference selection before first publication

Recorded 2 October 2026.

**Rule.** Until the first assessment is published, the stickiness test alone
selects the reference. A challenger that holds more qualifying providers than
the reference on 20 consecutive census days becomes the reference on the
twentieth day. There is no parallel period and no conversion ratio.

**From first publication onward** the full rollover procedure applies: 20
consecutive leading days, then 30 assessment days of parallel publication with
the ratio between the two published daily.

**Why.** Parallel publication protects people who rely on a published number.
Before launch nobody does, so there is nothing to convert and nobody to give
notice to.

**What it replaces.** A review on 25 September proposed fixing the reference on
that date, freezing it through the shadow period and starting the stickiness
clock at first publication. That proposal was never recorded in this file and
is not adopted. Under it, a reference that had already been overtaken would
launch on 3 November with a rollover certain, and the parallel period would
fall in the first weeks of the series.

**No discretion.** The `reference` flag in `candidates.json` changes only when
`data/track.md` reports the trigger for that grade, and it is changed on that
day. Leading means strictly more qualifying providers. A tie breaks the streak,
which is how the tracker already computes it.

**Position when recorded.** The Standard reference is GLM-5.3-Flash. DeepSeek
V4.1-Flash tied it on 29 September and has led on 30 September, 1 October and
2 October, 3 of 20. If the lead is unbroken, the trigger falls on the census of
19 October. If it breaks, the count restarts. This rule is recorded before
either outcome is known.

**Scope.** Standard only for now. Heavy and Frontier are not being launched
(rule 1.4), and a Heavy reference overtaken by the model it supersedes is
treated as evidence against launching the grade, not as a reason to adopt the
older model.

**Consequences for the build.**

- Provider accounts are opened to cover both checkpoints. Nine providers serve
  both at fp8 on 2 October (section 2, reading of 2 October).
- The shadow probe runs against both, so a change of reference before launch
  costs no shadow days.
- Methodology 1.0 names the reference this rule gives on the day it is frozen,
  and states the rule.

### 1.7 Decisions of 14 October

Recorded 14 October 2026. Seven decisions, taken together, on the
recommendations in roadmap version 6, section 1.4.

**D1. Route.** Hybrid. Every assessed observation is bought through
OpenRouter, pinned to one provider endpoint by its tag, with fallback switched
off. Six direct accounts run alongside as a control group: Novita, GMI Cloud,
SiliconFlow, BaseTen, Z.AI and DeepInfra. The control group never enters the
assessed figure.

**D2. Pricing basis.** The price listed for the pinned endpoint during the
delivery window, confirmed by the cost on the receipt to within one per cent.
Promotional discounts open to any buyer are included, and the figure with
discounts removed is published beside it. The venue's fee for buying credit is
excluded and stated. A provider whose receipt does not match is excluded that
day, with the reason published.

**Why D1 and D2.** On 2 October Novita listed GLM-5.3-Flash at $0.28 output
on OpenRouter and $0.50 on its own site. Testing direct while taking the price
from the listing, as version 4 planned, would have published a price nobody
paid. Price and delivery must be observed in the same place.

**D3. Launch threshold, amended.** A grade is first published only after the
checkpoint that is its reference has, on each of the last 20 consecutive census
days, held at least 10 qualifying providers and at least as many as every other
candidate in its grade. The days count whether or not the checkpoint was the
reference on them. This replaces the judgement recorded in the amendment to
rule 1.4 of 2 October with a rule. Census days, not assessment days. Every
model on the tracker's watchlist is placed in a grade or on the ignore list
within ten working days, because the rule depends on the candidate list being
complete.

**D4. Email on old commits.** Email privacy to be switched on in GitHub. The
existing commits are not rewritten unless the pseudonym is to be kept separate
from the owner's name, and in that case only before first publication.

**D5. DeepSeek V4.1-Flash.** Accepted tag `fp8` only. Providers tagged plain
`fp4` are excluded until they confirm in writing that they serve the published
form, fp8 with fp4 experts. Where a model card states two active parameter
figures, the larger governs: for this model, 16B during decode, not 8B during
prefill.

**D6. Launch on a gate.** The first assessment is published on the first
weekday on which all nine conditions in roadmap version 6, section 1.2, hold.
3 November was the target; on 14 October the realistic date became 5 November
at the earliest.

**D7. Frontier.** Not probed in shadow for now. A grade is launched only after
it has met the launch threshold and completed its own shadow period. Frontier
shadow probing to be reconsidered in November if Kimi K3 still holds 10 or
more. The same applies to Heavy. **Added 6 November:** Kimi K3.1 Pro, placed in
Frontier, had 10 qualifying providers against K3's 11 and is gaining; the
reconsideration covers both, and settles open item 12 first (rule 1.20).

### 1.8 A reference must allow thinking to be switched off

Recorded 14 October 2026, decision D8.

**Rule.** A checkpoint can be a reference only if its thinking mode can be
switched off. Eligibility is read each day from the census listing, field
`reasoning.mandatory` in `models.json`, and shown in `data/track.md`.
Checkpoints with mandatory thinking stay in the tracker but cannot be chosen,
and cannot trigger a change of reference however long they lead.

**Why.** The specification requires thinking to be off, because thinking
tokens are billed as output tokens. With thinking on, the same job would cost
an unpredictable amount more from one provider to the next, and the price
would stop comparing like with like. Allowing thinking at its lowest setting
was considered and rejected for the same reason.

**What found it.** The first probe test on 14 October. Every request for
GLM-5.3-Flash failed with "Reasoning is mandatory for this endpoint and cannot
be disabled", while DeepSeek V4.1-Flash passed with no thinking tokens. The
listing marks GLM-5.3-Flash `mandatory: true`, and has done on every census
day since 11 September. It was not checked when GLM-5.3-Flash was chosen.

**Candidates affected, from the listing on 14 October.** Thinking mandatory:
GLM-5.3-Flash, gpt-oss-120b, GLM-5.3 and Qwen 3.8 (2.4T). All other
candidates can switch it off.

**Consequences, applied 14 October.**

- Standard: DeepSeek V4.1-Flash becomes the reference now, by this rule, not
  on 19 October by rule 1.6. It has led GLM-5.3-Flash every day since
  30 September and leads every eligible candidate
- Heavy: GLM-5.2 becomes the reference. The grade remains unpublished
- The probe covers DeepSeek V4.1-Flash and DeepSeek V4 Flash 0731, the next
  eligible Standard checkpoint, so a second model stays in shadow
- Rule 1.6 continues to apply between eligible candidates

### 1.9 The frozen test piece

Recorded 14 October 2026.

`prompt.txt` is frozen at SHA-256
`140afc12e0c154fd2cb843197da5d3bc673c9e1cea6e0585236b2f41a2a8b24a`: the
instruction block, Act 1 Scene 2 of The Tempest and the opening of Act 2
Scene 1 (Project Gutenberg ebook 1540), ending on a speech by Sebastian. It
measured 7,613 input tokens on DeepSeek V4.1-Flash. The acceptance strings are
`ISLAND DUKE Prospero` and `LAST SPEAKER Sebastian`, compared without regard
to letter case, because the play prints names in capitals.

### 1.10 Decisions of 15 and 16 October

Recorded 20 October 2026, with the methodology pull request. Taken on 15 and
16 October and kept until now in the roadmap and the methodology checklist.

**Methodology, 15 October.**

- **D9. Correctness.** Every completed request must give both acceptance
  strings as its first two lines and stop at the 500-token limit. Two of three
  is not enough
- **D10. Blended price.** The blend, 16 input to 1 output, of the two
  interquartile means, not the mean of each provider's blend
- **D11. Window.** Every scheduled weekday is a window. A day with no probe
  counts as a failure for every provider and breaks the run of five
- **D12. Rounding.** Computed from unrounded per-token prices; published in
  US dollars per million to four decimal places, halves rounded up
- **D13. The five.** Counted in contributors, both for not publishing a day
  and for withdrawing a grade after 20 assessment days below five. Amends the
  maintenance floor in rule 1.4, which counted qualifying providers
- **D14. Emergency clause kept.** If the old reference has fewer than five
  contributors on five assessment days in a row during a parallel period, the
  period ends on its tenth assessment day, or at once if that has passed
- **D15. Producer.** "Malcolm Hunter (a pen name), trading as Hunterson"
- **D16. "Every other candidate"** in D3 means every other eligible candidate

**Response to the venue, 15 October.**

- **D17. Raw responses not published.** The census, the probe's listing
  snapshots and test records, and the rehearsals are kept privately. One
  SHA-256 manifest per raw day is published, written once
- **D18. Public history cleaned** by renaming the repository to
  `Hunterson-raw`, making it private, and creating the public `Hunterson` from
  a filtered copy of the history
- **D19. Price on receipts.** Each contributor's price is the receipt's cost of
  input, and of output, divided by the tokens counted. The listing is the check
- **D20. Written request** to the venue's sales team, narrow: the daily reading
  of the public listings, and derived figures with attribution. No raw
  republication
- **D21. Launch condition restated.** Launch does not wait on written
  permission from the venue; the risk is accepted knowingly and the
  methodology states the position as it stands

**Operations and publication, 16 October.**

- **D22. The census is taken by the London server at 06:15 UTC,** with
  GitHub's workflow as the backup from 06:41
- **D23. Only the mirror writes to the public repository**
- **D24. Domain `hunterson.org`;** contact `malcolm@hunterson.org`
- **D25. The price pages' design:** the output price as the headline, change
  shown without colour, a permanent page for each day, each provider's price
  shown, the shadow period shown and labelled
- **D26. Assessments stay private until the first publication**
- **D27. The grade is in every address from the first day,**
  `hunterson.org/GRADE/YYYY-MM-DD/`, and the downloadable data carries a grade
  column
- **D28. Readings outside the window, for research only.** The same test at
  weekends and at a random hour each day, kept privately in
  `data/offwindow/`, fingerprinted, and never part of the assessment, the
  reliability test or the run of five

### 1.11 Count independent sources, not names

Recorded 19 October 2026, decision D29.

**Rule.** Providers that resell inference served by another listed provider or
by a common network, or that are under common control, form a group. A group
counts as one provider in the qualifying count, and so in the choice of
reference and the launch threshold, and once in the contributor count for the
floor. In the price it gives one observation: that of the member with the
lowest output price paid, with its input price, among the members that pass
every test. Providers that rent GPUs from the same cloud, or run the same
serving software, are not a group.

**How a group is recorded.** On public evidence only, in `affiliations.json`,
with the evidence and the day it applies from, which is later than the day it
is recorded. Never applied backwards. Built into `scripts/assess.py` and
`scripts/track.py` on 19 October; the register is empty.

**Why now.** Written before any case has arisen, so that it is in methodology
1.0. A compute network planning to list on the gateways through several brokers
in the first quarter of 2027 would otherwise add several observations from one
source. Illustrative figures: ten independent providers at $0.85 and four
resellers of one network at $0.40 give $0.7938 counted by name and $0.8500
counted by source.

### 1.12 Speed limits, from windows 1 to 4

Recorded 20 October 2026, with the methodology pull request.

**Rule.** A provider passes the speed test if the median first-token time of
its completed requests is within 3 seconds and their median speed, from the
first token, is at least 30 output tokens per second. Replaces the provisional
2 seconds.

**Evidence.** In windows 1 to 4, several DeepSeek V4 Flash 0731 providers sat
between 2 and 3 seconds to the first token, and which of them fell over the
line changed from day to day. Unofficial figures, reliability set aside:

| Window | 0731 at 2 seconds | 0731 at 3 seconds |
|---|---|---|
| 15 October | 8 contributors, $0.4163 | 9, $0.4650 |
| 16 October | 6, $0.2510 | 9, $0.4168 |
| 19 October | 4, no price | 6, $0.4040 |
| 20 October | 5, $0.5959 | 9, $0.4948 |

At 3 seconds the figure stayed between $0.40 and $0.49 with a price every day;
at 2 seconds it ran from $0.25 to $0.60 and once had none. The limit changed
neither DeepSeek V4.1-Flash nor V4.1-Flash-1017 in any window. Providers
genuinely slow, at 3.5 to 25 seconds, are excluded either way. The speed floor
of 30 tokens a second excluded Morph once (27, on 19 October) and Mancer 2 on
0731 at 23 to 25; it is unchanged.

### 1.13 Every fingerprint is timestamped by two independent services

Recorded 21 October 2026 (decision D33), with the timestamp pull request.

**Rule.** When a fingerprint file is written, its hash is sent at once to
OpenTimestamps, which anchors it in the Bitcoin blockchain within a few hours,
and to FreeTSA, which signs it within seconds under RFC 3161. Both proofs are
published beside the fingerprint and kept in both repositories. Each
assessment is fingerprinted, one fingerprint per file, and stamped when the
assessor commits it, which is before publication. A proof is written once; an
OpenTimestamps proof is completed once, when its Bitcoin block confirms, and is
otherwise never changed. A request that fails is retried on the next run and
recorded; it never stops the mirror or a publication. Only hashes leave the
machine.

**Evidence.** A fingerprint proves content, not date: git records whatever
time a commit states. The public repository was deleted and recreated on
16 October, so nothing in it independently shows when a fingerprint first
appeared, and until this rule the fingerprints existed only there. Methodology
0.9 promised a cryptographic timestamp in square brackets. Two services,
because each covers the other's weakness: the authority signs at once but
rests on trusting its key; the Bitcoin anchor needs no trust in anyone but
takes hours.

**Why one fingerprint per assessment file.** The assessor writes each
checkpoint's file once, but can add a file to an earlier day, for example when
a checkpoint is placed after its windows ran. One fingerprint per day would
then change, and stop the mirror; one per file makes the addition a new
fingerprint.

**Limit.** Fingerprints written before the first run were stamped on it, and
prove existence from then, not from the day of their records. The moment is
recorded in `data/hashes/stamping-began.txt`.

### 1.14 The figures are published under the Hunterson Data Licence

Recorded 21 October 2026 (decision D32), with the licence pull request, before
any figure was published.

**Rule.** The figures are free to view, copy, quote and chart, and free to use
in research, teaching, journalism and any organisation's own analysis, with
credit. Using them to set an amount paid under a contract, value or settle a
financial instrument, or measure a fund or make up an index needs a free
registration, effective when the email is sent. Distributing them as a data
service, or joining their history to another series, needs an agreement. A use
registered before any fee is announced stays free for as long as it lasts; any
fee for new uses is announced twelve months ahead and is the same for everyone
in a class; the free uses never narrow for published figures. The methodology,
the census tracker and the written material stay under CC BY 4.0; the
fingerprints and timestamp proofs are in the public domain. Full terms in
`LICENCE-DATA.md`.

**Evidence.** IOSCO's principles for price reporting agencies require a
methodology that explains how assessments are made, audit trails, conflicts
policies and complaints procedures; none requires free commercial reuse. Under
CC BY 4.0 "for any purpose", anyone could have settled contracts on the
figures, built them into another index or redistributed and continued the
history without anyone knowing, and a figure once released under CC BY stays
there. The registration is what tells users of every methodology change,
rollover and correction, which the principles expect anyway, and the first
registration marks the first contractual citation.

**Limits.** It rests on contract more than on property rights, and is enforced
in practice through the compliance habits of the institutions that make
benchmark uses. A solicitor reads it before the first registration.

### 1.15 Service classes, and caching (D34, D35)

Recorded 22 October 2026, before methodology 1.0 is fixed and before window 9,
the first that can produce a figure, so that the run of five shadow figures is
made under one procedure.

**D34. Tiers sold for lower or higher priority are not observed.** DeepInfra
sells the reference three ways on the venue, all at fp8: `deepinfra/fp8/flex`
at $0.112 input and $0.336 output per million, `deepinfra/fp8` at $0.14 and
$0.42, and `deepinfra/fp8/priority` at $0.21 and $0.63. Its own pages say the
flex tier is billed at 0.8 times the standard price, gives way to standard
traffic, and when the model is busy waits up to ten minutes for capacity, then
runs or is refused; the priority tier is billed at 1.5 times and served first.
From window 4 the probe bought flex, as the lowest-priced endpoint. Through the
venue, flex took 1.98, 4.35 and 1.39 seconds to its first token in windows 4 to
6, and 21.5 seconds on 1017 in window 5; on 21 October DeepInfra bought direct,
at its standard tier, took 0.99 seconds. The standard tier is not immune: it
took 4.71 seconds in window 3. On the days flex passed every test it was among
the cheapest contributors and the interquartile mean dropped it, so the price
was unchanged by it; its effect was on the count. Each provider's observation
is now its lowest-priced endpoint of standard priority. The tiers are listed in
`panel.json` under `service_tiers`, with the provider's description and the
first window each applies to, 23 October 2026; the probe leaves them out when
choosing, and the assessor's Listed test excludes anything bought on one from
that date. Earlier windows are unchanged.

**D35. Cached replies stay excluded.** In window 4 SiliconFlow, bought both
through the venue and direct, and StreamLake reported 7,168 of about 7,613 input
tokens as cached on some requests, and were charged about 73 per cent less; in
window 5 StreamLake did so on one request, and in window 6 nobody did. The
unique first line means a cache keyed on the start of the prompt cannot match,
so the cause is unconfirmed. Excluding such replies, as the methodology already
did, is kept, and the number excluded for it is recorded each day. If cached
replies exclude more than a quarter of any probed panel in five windows in a
row, a new test piece with unique text throughout is proposed with 30 days'
notice. Changing the test piece now was rejected: it would need a new frozen
hash and a rehearsal before window 9, would break comparison with windows 1 to
8, and would not help if the cause is a quirk of billing.

### 1.16 GPU-hour prices, collected for the derived series (D36)

Recorded 23 October 2026. Never an input to the assessment.

**The rule.** From the first window after this rule is merged, the London
server reads the GPU-hour prices of a small panel of GPU clouds twice a day:
after the census (the "morning" reading, about 06:20 UTC) and after the window
(the "window" reading, about 14:40 UTC, so that the price beside each day's
assessment was read in the same hour). Each reading goes to
`data/gpu/DATE-HHMM/`, written once, kept privately and fingerprinted like the
census. The sources are in `gpu_sources.json`. A source is read only through
its provider's own customer API, with the project's own key, and only once its
terms have been read and it has been enabled by pull request. Collection starts
before the derived series is published because a history of GPU-hour prices
from the first day of the assessment cannot be collected later.

**What it is not.** It is not a GPU price index and is never published as one:
Silicon Data's indices are to settle CME's proposed compute futures, which
the CFTC is still reviewing (section 9), and Ornn's are to settle ICE's. It is
a panel of list prices, shown as list prices. It does not replace the rule that Hunterson never derives its own assessment from another
assessor's number: the derived series uses these primary prices, and cites the
exchange-settled indices only in commentary.

**The sources on 23 October.** Novita and DeepInfra, both in the reference's
panel, so that each one's own GPU-hour price can be set beside its own token
price. Novita's reply gives on-demand, spot and prepaid prices and a stock
level; DeepInfra's gives a price per GPU configuration and whether it is
available. RunPod and Lambda are listed but not enabled: each needs an account
opened with the project mailbox and its terms read first.

Novita states its prices in hundred-thousandths of a dollar. Its H100 SXM
read 339000 on demand and 170000 spot on 23 October, which are $3.39 and $1.70
an hour, the prices on its public page that day. The reply's "precision"
field, 10, is not the number of decimal places, as the documentation says, and
is not used. Its prepaid prices are per month, read as hourly rates at 730
hours a month, the count CME's proposed compute futures use: $2.76 an hour
for twelve months that day. Any price outside $0.02 to $100 a GPU-hour is reported as a
problem, in case a provider's scale changes.

**How it will be used, from January 2027.**

- **Break-even jobs per GPU-hour:** a GPU-hour price divided by what one test
  job earns, input and output together. On window 6's receipts, $0.2168 a
  million input tokens and $0.8569 a million output, one job earned $0.002079,
  79 per cent of it from input. Dividing by the output price alone, as first
  planned, would overstate what a GPU must produce almost fivefold. Shown as a
  range, from spot to on-demand prices, never as one number
- **Achievable jobs per GPU-hour:** from a serving benchmark of the reference
  at the methodology's speed floor; the source is not yet chosen
- **Break-even load factor:** the first divided by the second, the share of the
  hour a GPU must be busy to pay its rent. It replaces "implied margin", which
  assumes a GPU is never idle
- **The spot discount:** spot against on-demand, and the stock levels at the
  two readings, as evidence of idle capacity

### 1.17 Market data from OpenRouter's Data API (D38)

Recorded 23 October 2026. Never an input to the assessment.

**The rule.** Once a day, after the census and its GPU reading, the London
server reads OpenRouter's published Data API with the project's own key, into
`data/market/DATE-HHMM/`, written once, kept privately and fingerprinted like
the census. What is read is in `market_sources.json`:

- **Every day:** tokens bought each day by model (the top 50 and one row for
  the rest); the same for requests that call tools; the same for each length
  of request, from 1,000 to 10 million tokens; and the share of traffic by
  task over the trailing seven days. The daily rankings cover the last four
  completed days, so readings overlap, a missed day is filled by the next, and
  any figure OpenRouter restates is caught
- **In the first reading of each week:** the top 200 apps by tokens over the
  previous week, and the top 100 in each of fifteen subcategories, which says
  which apps are agents; the median cost of an agent session, by harness,
  model and number of turns, every page; and the benchmark scores the API
  serves
- **Once:** the history the API still serves, from 1 January 2025: the daily
  rankings by calendar year and the app rankings by calendar month

**Why now.** Three of the datasets are served only as they stand: the task
shares over the trailing week, the session costs and the benchmark scores. A
reading not taken is lost. The rankings are served back to 1 January 2025
today; the backfill keeps a copy under the licence in case that changes.

**The licence.** OpenRouter's documentation, read on 23 October 2026, states
that the data is licensed under CC BY 4.0, may be copied, redistributed and
built on, including commercially, with attribution, is intended for analysis,
reporting and visualisation, and is not intended to be re-served as a
competing free API. It is read through the API OpenRouter publishes for it, so
this is not the scripted reading of its listings for which written permission
was requested (D20). The responses are still kept privately,
as the census is (D17), and any figure derived from them is published with
"Source: OpenRouter (openrouter.ai/rankings), as of {as_of}. Licensed under CC
BY 4.0.", with the as_of date the response gives. The benchmark scores are
Artificial Analysis's, Design Arena's and OpenRouter's own, and are cited to
each source as the response names it.

**Limits.** 30 requests a minute per key and 500 a day per account. A daily
reading makes 8 requests and the first of the week up to about 37; the
backfill about 370, once. Requests are spaced 2.5 seconds apart, and a reading
stops early if five requests in a row are refused.

**What it is not.** OpenRouter is one venue, and its customers lean towards
developers and coding agents, so its shares describe its own customers, not
the whole market, and are labelled so wherever they are used. Token counts use
each provider's own tokenizer, so they are not exactly comparable across
models.

**How it will be used.**

- **Volume beside price:** which models are bought, not only offered, and how
  much; an early sign of a challenger to the reference
- **The agent share:** tokens in requests that call tools, and in agent apps,
  as a share of all tokens
- **How typical the test job is:** the test job is about 8,000 tokens; the
  rankings by length of request show what share of the market's tokens sit in
  requests of that size
- **The cost of agent work:** the median cost of an agent session, set against
  the benchmark scores, for commentary on what a unit of agent work costs
- **Capability at a change of reference:** the benchmark scores of the old and
  new reference on the day, so the published conversion ratio can be read
  beside the difference in capability

### 1.18 The watchlist cleared, 26 October 2026

The tracker's watchlist held ten models, most of them since the first census on 11 September. Rule 1.7 (D3) requires every model on it to be placed in a grade or on the ignore list within ten working days, which from 14 October is 28 October, because the launch threshold depends on the list of candidates being complete. All ten are placed, by active parameters under rule 1.1:

| Model | Active | Grade | Accepted tag | Qualifying, 26 Oct |
|---|---|---|---|---|
| DeepSeek V4 Flash 0423, `deepseek/deepseek-v4-flash` | 13B | Standard | fp8 | 9 |
| MiniMax M3, `minimax/minimax-m3` | 23B | Standard | bf16 | 0 |
| MiMo-V2.6-Flash, `xiaomi/mimo-v2.6-flash` | 15B | Standard | fp8 | 6 |
| Qwen3.5 397B A17B, `qwen/qwen3.5-397b-a17b` | 17B | Standard | fp8 | 4 |
| GLM-5.1, `z-ai/glm-5.1` | 40B | Heavy | fp8 | 11 |
| GLM-5, `z-ai/glm-5` | 40B | Heavy | fp8 | 7 |
| DeepSeek V4 Pro 0423, `deepseek/deepseek-v4-pro` | 49B | Heavy | fp8 | 8 |
| DeepSeek V3.2, `deepseek/deepseek-v3.2` | 37B | Heavy | fp8 | 4 |
| Kimi K2.7 Code, `moonshotai/kimi-k2.7-code` | 32B | Heavy | int4 | 5 |
| Gemma 4 31B, `google/gemma-4-31b-it` | 30.7B, dense | Heavy | bf16 | 2 |

**None can change the Standard result.** On each of the 20 census days from 7 to 26 October, none of the four Standard placements had more than nine providers at any one declared precision, whatever its native precision proves to be, while the reference had 14 to 16 qualifying providers. The reference's run under rule 1.7, and gate condition G4, stand. All four can switch thinking off, so all four are eligible under rule 1.8 and are now challengers the tracker watches.

**Native precision is provisional for all ten.** The `config.json` files were not read for these placements, so each accepted tag is set from the lab's published description, a third party's reading of the repository, or the family's precedent, as each entry in sections 3 and 4 says. Each is confirmed from `config.json` before the model is probed or could become a reference, as 1017's hash was. Until then a wrong tag changes only the tracker's counts, never an assessment.

**Two placements sit inside the 20 per cent band around the 30B boundary (rule 1.1):** Gemma 4 31B, dense at 30.7B, 2 per cent above the line, and Kimi K2.7 Code at 32B, as Kimi K2.6. Both are on the record for the boundary's annual review. Gemma 4 31B is the first dense model above the line, and the closest to it of any model placed.

**Two reached the watchlist only on endpoints of no declared precision.** Qwen3.5 397B A17B and DeepSeek V3.2 had six providers each marked "unknown", which the methodology's rule, five providers at one declared precision, does not count. They are placed anyway, since placing them costs nothing and keeps the list complete.

**Aliases.** The undated `deepseek/deepseek-v4-flash` and `deepseek/deepseek-v4-pro` are the April preview checkpoints, listed as DeepSeek V4 Flash 0423 and V4 Pro 0423 (canonical slugs ending `-20260423`), and are separate products from 0731, 0813 and the V4.1 checkpoints. `xiaomi/mimo-v2.6-flash` names `XiaomiMiMo/MiMo-V2.6-Flash-RL`, canonical slug `xiaomi/mimo-v2.6-flash-20260921`.

### 1.19 Decisions for methodology 1.0, 24 to 29 October 2026

Recorded with methodology 1.0, fixed on 30 October 2026. Each is written into the methodology where shown.

- **D39. The test job's length is stated, watched and measured, not changed (section 3).** The test job, about 7,600 input tokens and 500 output, falls in a band of request lengths that carried about 8 per cent of the tokens bought through the venue on 28 October 2026. No provider of any probed checkpoint prices by length, so the price per token paid is also what a longer request pays for fresh tokens; where a provider sets a price above some length, the assessed price is the price below it. The listings are checked each weekday, and the assessor's report shows any such price. Lengthening the test job was rejected: it would restart the shadow run, need a new frozen hash and break comparison with the windows before it
- **D40. The leading challenger is published beside the reference; a tie is decided by volume; a stale reference is flagged (sections 4.5 and 16).** A challenger with the same number of qualifying providers as the reference leads on that census day if its tokens bought through the venue over the previous seven days were at least 1.5 times the reference's; without those figures a tie breaks the run, as before. The tie rule applies from the census of 31 October 2026, and governs which model is the reference, not whether a grade can launch (section 4.6). The reason: every provider serving DeepSeek V4.1-Flash-1017 at fp8 also served the reference, so without it a challenger that buyers had already moved to could at best tie, and the reference could trail its buyers for months. Choosing the reference by volume, and making 1017 the reference by decision, were rejected. On 29 October 1017 had 15 qualifying providers against the reference's 16, one of them, Mistral, serving 1017 alone
- **D41. Days of failed delivery: no further rule (section 7).** The figure moved by more than a tenth between windows on four of ten occasions in the shadow period, mostly because of who delivered. Smoothing would publish, for some day, a price nobody paid. Users who need a steadier figure average it over a period
- **D42. The venue's position is stated in its own terms, dated, with what follows a refusal (section 8)**
- **D43. The IOSCO principles: a separate statement, `IOSCO.md`, says paragraph by paragraph how each is met, and where it is not (section 17).** With four additions to the methodology: why the window is the hour it is; records kept at least five years and made available to market authorities; complaint records kept five years; and a yearly review
- **D44. The cached input price is to be bought, not read,** by a separate test, for the planned series in section 16; never part of the Standard figure
- **D45. Checkpoints of one family as one grade:** to be set out by the end of November 2026 and decided in December, and, if adopted, introduced under section 12 with 30 days' notice
- **D46. The control group is to be widened** until it could carry a figure if the venue were lost; the methodology no longer fixes its size (section 8)
- **D47. The venue's market data enters the rules only through D40's tie rule (section 4.5).** Every other stream collected beside the price is never an input

### 1.20 Two models placed, 6 November 2026

Rule 1.7 (D3), and section 4.6 of the methodology, require every model seen in the census with five or more providers at one declared precision to be placed in a grade, or recorded as not relevant, within ten working days. On 6 November the tracker's watchlist held two models. Both are placed by active parameters under rule 1.1. Unlike the placements of 26 October, the precision, parameters and commit hash of each were read from its own repository on 6 November, so none is provisional:

| Model | Active | Grade | Accepted tags | Qualifying, 6 Nov | Eligible under rule 1.8 |
|---|---|---|---|---|---|
| Kimi K3.1 Pro, `moonshotai/kimi-k3.1-pro` | 104B | Frontier | mxfp4, fp4 | 10 | yes, on the listing; see below |
| MiniMax M3.1 Flash, `minimax/minimax-m3.1-flash` | 23B | Standard | mxfp8, fp8 | 3 | no, thinking mandatory |

**Kimi K3.1 Pro, placed two weeks before the deadline.** The venue listed it from the census of 24 October, served by Moonshot alone. Its weights were first committed to Hugging Face on 2 November, and other providers took it up from the census of 5 November. It first had five providers at one declared precision on 6 November, five at mxfp4 and five at fp4, so the deadline was 20 November. Counted under rule 1.3 it had 8 qualifying providers on 5 November and 10 on 6 November, against Kimi K3's 11. It is a new release, not a new version of K3 (methodology section 4.5), so it can become Frontier's reference only by the stickiness rule. Frontier has never been published, so on our reading a change of reference there would follow the rule before the first publication, with no parallel period.

**MiniMax M3.1 Flash cannot affect the Standard result.** It reached the watchlist only through five providers marked "unknown", which the rule does not count, as Qwen3.5 397B A17B and DeepSeek V3.2 did (rule 1.18). On the 15 census days on which it has been listed, to 6 November, it never had more than four providers at one declared precision, while the reference had 15 or 16 qualifying providers. Its thinking is mandatory on the listing, and its model card offers effort levels from low to max with no way to switch thinking off, so it cannot be chosen under rule 1.8 however many providers it gains. It is placed so that the list stays complete.

**Thinking in the Kimi K3 family: the listing and the model maker disagree.** The listing marks both Kimi K3 and Kimi K3.1 Pro `mandatory: false`, with "none" among the supported efforts, so the tracker shows both as eligible. Moonshot's model cards say otherwise. K3's says "Kimi K3 always has thinking enabled"; K3.1 Pro's gives the thinking effort as "low", "high" or "max", with no setting that switches it off. Rule 1.8 reads eligibility from the listing, so neither placement changes. But providers have been seen to ignore the venue's switch and return only thinking, as Novita has on the Standard reference (methodology section 6). If thinking cannot in fact be switched off, every provider of either model would be excluded each day for returning thinking, Frontier could produce no figure, and it might have no eligible reference at all. One request to each through the venue, with thinking switched off, settles it before D7's reconsideration this month (open item 12).

**Kimi K3's repository has moved on from its recorded hash.** Section 5.1 records `c5d1dd4`, the initial commit of 27 July. Since then the repository has added README changes and evaluation results, which change nothing, and on 20 August an update to `encoding_k3.py`, the file that formats prompts before the model sees them. Under section 4.5 of the methodology a change to the chat template is a new checkpoint. Frontier is not published, so nothing turns on it now; the change is to be read before Frontier is probed (open item 13).

### 1.21 How the parallel period is run, 16 November 2026

Section 4.5 of the methodology sets the parallel period: after the first publication, a challenger that leads the reference on 20 census days in a row is tested and published beside it for 30 assessment days, with the ratio between the two prices each day; then it becomes the reference, and the average ratio over the period is published. Four points the section leaves open are settled here, before any period starts, so that none is decided with figures in view. None changes the test or the calculation of either price.

- **How a period starts.** It is declared in `candidates.json`, under `changes`, by a pull request merged once the census shows the twentieth day of the run, and before the first day of the period, the next assessment day. The declaration names the outgoing and the incoming checkpoint, the first day, and the day the run was completed. The assessor never starts a period by itself.
- **The ratio.** Each day, the incoming checkpoint's published price divided by the outgoing one's, to four places, halves up, for output, input and blended. A day on which either has no published price has no ratio. The average ratio is the average of the published daily ratios over the days that have one, to four places, with the number of those days given beside it; it is the ratio to multiply a price on the outgoing reference by, to convert it to the incoming one.
- **When the switch happens.** The 30th assessment day is the last day of the period. Both are published that day, and the average ratio with them. The incoming checkpoint is the reference from the next assessment day, whose page gives the same average ratio as the conversion. For a period starting on Wednesday 25 November 2026, the last day is Thursday 7 January 2027 and the switch is on Friday 8 January.
- **The emergency rule.** A day counts towards it when the outgoing reference has fewer than five contributors, for whatever reason, including a window that did not run. If the fifth such day in a row falls before the period's tenth day, the period ends on its tenth day; if on or after it, the period ends that day.

During a period the incoming checkpoint is shown in the leading challenger's place, published rather than for information, with its own table of providers; the data files carry it in the challenger columns, with its status, the day of the period and the ratios. Built in pull request 42 (roadmap step 61).

**Declared 24 November 2026.** DeepSeek V4.1-Flash-1017 completed its run on the census of 24 November, with 19 qualifying providers to the reference's 14. It led on every census day from 5 November, with no tie, by one provider on the first day and two or more on each day after. The change is declared in `candidates.json`: the period runs 30 assessment days from Wednesday 25 November 2026 to Thursday 7 January 2027, leaving out 25 December and 1 January, and V4.1-Flash-1017 is the reference from Friday 8 January 2027. It stays pinned at commit `1bae0e1`. Its later commit `08c8657`, of 10 November, adds the chat template as a file of its own without changing the format, and the input measured on every provider is unchanged, so under Rule 5 it is not a new version. The census of 24 November was taken at 00:04 UTC by the backup run on GitHub, which had started late, not at 06:15 UTC by the server; the listing the probe read at 05:12 UTC that day gave the same counts, 19 and 14.

### 1.22 Two models placed, 2 December 2026

Rule 1.7 (D3), and section 4.6 of the methodology, require every model seen in the census with five or more providers at one declared precision to be placed in a grade, or recorded as not relevant, within ten working days. Two models reached that count in November. Both are placed in Standard by active parameters under rule 1.1. As in rule 1.20, the precision, parameters and commit hash of each were read from its own repository, on 2 December, so neither placement is provisional:

| Model | Active | Grade | Accepted tags | Qualifying, 2 Dec | Eligible under rule 1.8 |
|---|---|---|---|---|---|
| Nemotron 3.5 Super VL, `nvidia/nemotron-3.5-super-vl` | 12B | Standard | bf16 | 1 | yes |
| gpt-oss-20b, `openai/gpt-oss-20b` | 3.6B | Standard | mxfp4, fp4 | 5 | no, thinking mandatory |

**The deadlines.** Nemotron 3.5 Super VL first had five providers at one declared precision, nvfp4, on the census of 20 November, so it was due to be placed by Friday 4 December; it fell to four on 1 December, which does not lift the deadline. gpt-oss-20b first had five, at fp4, on 24 November, due by Tuesday 8 December. Both are placed together.

**Nemotron's accepted tag is bf16, not nvfp4.** The venue names NVIDIA's BF16 repository as the model, and that repository's `config.json` sets bfloat16 with no `quantization_config`, so under section 5 of the methodology its native precision is bf16. NVIDIA also publishes an NVFP4 repository, which its card describes as the quantised release, made by quantisation-aware distillation from the BF16 model, and which Hugging Face records as a quantised derivative of it. Its weights are therefore not the BF16 checkpoint's weights stored another way but a separate checkpoint, with its own repository and hash, so providers tagged nvfp4 or fp4 serve a different product, as section 4.5 treats new weights. Rule 1.3, which settles which provider tags name a format the maker published, does not decide this case: it assumes one checkpoint. The provisional fp8 tags of GLM-5.1 and GLM-5 (sections 4.4 and 4.5) rest on the maker's FP8 releases being described as native; they are to be read the same way, from each repository's `config.json` and card, before either model is probed.

**Neither choice can change the Standard result.** Had the NVFP4 release counted, Nemotron would have had at most nine qualifying providers on any census day, from 20 November; at bf16 it has never had more than two. On every census day since 15 October the reference has had at least 13, and 1017 at least 17 since 5 November. Its thinking can be switched off, on the listing and on its model card, so it is eligible under rule 1.8 and becomes a challenger the tracker watches.

**gpt-oss-20b is never a reference,** like gpt-oss-120b (section 3.3): thinking is mandatory on the listing, and its model card offers reasoning levels low, medium and high, with no setting that switches it off. Its native precision is mxfp4, from `config.json`, the only compressed format OpenAI publishes for it, so providers tagged fp4 count under rule 1.3. Five qualifying providers, on 2 December, is the most it has had on any census day since 11 September. It is placed so that the list stays complete.

**Nothing assessed changes.** Placing a model adds it to the tracker's table and takes it off the watchlist. Neither is probed, and no assessment or published figure changes.

### 1.23 Families of checkpoints, 11 December 2026

Decided on 11 December 2026 and announced the same day as methodology 1.1 (`notes/methodology-1.1.md`), to take effect on Monday 11 January 2027 if adopted after comment. Until then nothing assessed or published changes. How the rule is applied:

- **Membership.** The same lab; an identical architecture in `config.json`; an identical tokenizer, `tokenizer.json` and `tokenizer_config.json`; the same published precision; released by the lab as an update; and the lab's own list price for the new checkpoint equal to its price for the family's newest member on the day before the new one was first listed. The lab's price is read from its own endpoint on the venue, or failing that from its own published API price list. A lab with no price of its own cannot form a family. A checkpoint that fails any test is a new model, and a challenger under section 4.5 as now.
- **What is bought.** For each provider, the newest member it lists at an accepted precision in the listing the probe reads for the window. There is no fallback to an older member when the newest fails a test: the provider is excluded that day.
- **Reliability.** Counted for each provider across the family: a window counts if the provider completed requests on the member it was bought on that day.
- **Same input.** Each member against the median of its own panel, since a change to how prompts are formatted can shift input counts.
- **Counting.** A provider counts once, whichever members it sells. Rule 10 applies as now.
- **Retirement.** An older member stops counting once a newer one has led it on qualifying providers for 20 census days in a row, or at once if the lab's prices for the two part. Providers that sell only the retired member then drop out.
- **Publishing.** The page names the family, gives the number of contributors bought on each member, and shows the member each contributor was bought on in the providers' table.
- **Between families.** Section 4.5's stickiness, parallel period and conversion ratio govern only changes between families. The stale-reference note compares the family with the leading eligible model outside it.

**The DeepSeek V4.1-Flash family**, named on the site "DeepSeek V4.1-Flash, newest checkpoint each provider sells":

| Member | Venue name | Released | Pinned commit |
|---|---|---|---|
| DeepSeek V4.1-Flash | `deepseek/deepseek-v4.1-flash` | 10 September 2026 | `5254448103b6254fc646dacbca1cbbf20e9216c1` (section 3.4) |
| DeepSeek V4.1-Flash-1017 | `deepseek/deepseek-v4.1-flash-1017` | 17 October 2026 | `1bae0e1088993b9b82de08f59de5be5a34e42170` (section 3.5) |
| DeepSeek V4.1-Flash-1214 | `deepseek/deepseek-v4.1-flash-1214` | 14 December 2026 | `1589ebaad349c28fa53ee02584ff0b48c1728522` (section 3.13), joined 15 December |

1017 passed every test on 9 November 2026, read at the pinned commits. `config.json`, `model.safetensors.index.json`, `tokenizer.json` and `tokenizer_config.json` are the same files in both repositories. Both are published at fp8. The 48 weight files all differ, so 1017 is a new checkpoint. DeepSeek's own price for both is $0.30 input and $1.20 output per million tokens, on the same schedule of lower prices at weekends and some hours. DeepSeek released it as an update. The one difference: V4.1-Flash's repository carries a `chat_template.jinja`, added on 1 October, and 1017's does not at its pinned commit. Both carry the same `encoding` folder, DeepSeek's own code for formatting prompts, and the input counts agree: medians of 7,618 and 7,615 tokens on 9 November, the three tokens being the checkpoint's name in the request's first line. On the census of 10 December, DeepSeek's own listing on the venue was for 1017 alone, at $0.30 and $1.20.

**V4.1-Flash retires at once.** 1017 led it on qualifying providers on every census day from 5 November, and completed 20 on 24 November (rule 1.21), so V4.1-Flash stops counting the day the rule takes effect, and the family is 1017 alone on 11 January.

**The backtest** in the announcement was worked out with the assessor's own tests, unchanged, on every window from 27 October to 10 December 2026. It reproduces exactly the ten figures for 27 October to 9 November in the setting-out of 9 November. It is to be kept as a regression test with the code that applies the rule.

**DeepSeek V4.1-Flash-1214 joins the family, 15 December 2026.** Listed on 14 December, it passes every membership test as read on 15 December (rule 1.24, section 3.13): DeepSeek's checkpoint, released as an update to V4.1-Flash and 1017; `config.json`, `tokenizer.json` and `tokenizer_config.json` the same files as 1017's; published at fp8 with fp4 experts, as 1017; and DeepSeek's own listing on the venue gives it the same price schedule as its listing for 1017 on 13 December, the day before 1214 was listed. Its pinned commit is `1589ebaad349c28fa53ee02584ff0b48c1728522`. So on 11 January the family is 1017 and 1214, not 1017 alone as the announcement of 11 December expected, and each provider is bought on 1214 once it sells it. The announcement stays as published; the response on 11 January says so.

**The code, 15 December 2026.** `scripts/family.py` applies the rule, with the family declared in `candidates.json` under "families", in force from 11 January 2027; `tests/test_family.py` keeps the backtest, and gives every family figure in the announcement's table from the probe records. Five points the rule leaves to its application, settled in the code:

- **Retirement is read from the census, not declared.** An older member stops counting from the first census day on which a newer one has led it, as the tracker counts, for 20 days in a row. Read so, V4.1-Flash stops counting on 24 November, as above. The census is taken before the window, so a member that stops counting on a census day is not bought in that day's window.
- **A lab's prices can part only on a day it lists both.** DeepSeek has never listed two members on one census day: its own endpoint moved from V4.1-Flash to 1017 between the censuses of 17 and 18 October, and from 1017 to 1214 between those of 14 and 15 December. A lab that stops listing an older member has not changed its price for it, so that alone retires nothing.
- **A member not probed in the window cannot be bought.** A provider whose newest member was not probed that day is bought on the newest that was. Every member is in the probe from the day it is placed (rule 1.24), so this should not arise.
- **A provider listing a member only on a tier that is not observed** (D34) is shown as excluded on the newest member it lists, as for a single checkpoint.
- **The family's own file.** From 11 January the family is the reference in a file of its own, `data/assessments/DATE/deepseek-v4.1-flash-family.json`, and each member's own file is a shadow. The image card names it "DeepSeek V4.1-Flash family", since the full name does not fit; the page and the post give the full name. The what-moved line runs across the first family day, since the move from 1017 to its family is not a change between families.

### 1.24 Three models placed, 15 December 2026

Rule 1.7 (D3), and section 4.6 of the methodology, require every model seen in the census with five or more providers at one declared precision to be placed in a grade, or recorded as not relevant, within ten working days. Three models are placed, by active parameters under rule 1.1. As in rules 1.20 and 1.22, the precision, parameters and commit hash of each were read from its own repository, on 15 December:

| Model | Active | Grade | Accepted tags | Qualifying, 15 Dec | Eligible under rule 1.8 |
|---|---|---|---|---|---|
| DeepSeek V4.1-Flash-1214, `deepseek/deepseek-v4.1-flash-1214` | 16B, as 1017 | Standard | fp8 | 11 | yes |
| Qwen4-35B-A3B, `qwen/qwen4-35b-a3b` | 3B | Standard | bf16, fp8 | 7 | yes |
| Amazon Ergo, `amazon/ergo-1.0` | 55B | Heavy | mxfp4, mxfp8, bf16 | 9 | no, thinking mandatory |

**The deadlines.** Amazon Ergo first had five providers at one declared precision, mxfp4, on the census of 5 December, so it was due to be placed by Friday 18 December. Qwen4-35B-A3B first had five, at fp8, on 8 December, due by Tuesday 22 December. DeepSeek V4.1-Flash-1214 was listed on the venue at 12:23 UTC on 14 December and had eleven at fp8 on its first census day, 15 December, due by Wednesday 30 December, counting the assessment days. All three are placed together.

**DeepSeek V4.1-Flash-1214 is a new checkpoint of the reference's model, and is added to the probe.** Its `config.json`, `tokenizer.json` and `tokenizer_config.json` are the same files as 1017's, its weights the same size, and all 48 weight files differ, so it is a new checkpoint, as 1017 was of V4.1-Flash. DeepSeek describes it as an upgraded release building on V4.1-Flash and 1017, and lists it on the venue on the same price schedule as 1017 the day before it was listed. It is added to the probe as a fourth checkpoint, as 1017 was on its release day (section 3.5), so that its shadow windows build up: it is assessed each window and its file published with the others, but it publishes no figure, and the pages, the card and the post are unchanged while the parallel period runs. It reads as a member of the DeepSeek V4.1-Flash family under rule 1.23, which takes effect on 11 January 2027 if methodology 1.1 is adopted; the code that applies the rule comes in its own pull request.

**Its lead counts from today.** On 15 December it had eleven qualifying providers to the reference's nine, so the tracker counts it leading, day 1 of 20. If it leads on every census day, its twentieth is Sunday 3 January 2027, inside the parallel period that ends on 7 January. What a run completed during a parallel period starts is open item 14, settled on 15 December by rule 1.26.

**Qwen4-35B-A3B counts at bf16 and fp8.** The venue names Qwen's own repository, whose `config.json` has no quantization_config and whose weights are bfloat16, so its native precision is bf16. Qwen also publishes `Qwen/Qwen4-35B-A3B-FP8`, which its card describes as the post-trained model's weights quantised to fp8 in blocks of 128 by 128, with the BF16 repository as its base. Those are the same weights stored another way, not weights of their own as NVIDIA's distilled NVFP4 release was (rule 1.22), so the maker publishes the checkpoint in two formats and, under rule 1.3, the exact tags bf16 and fp8 both count. Its thinking can be switched off, so it is eligible and a challenger the tracker watches. With seven qualifying providers it cannot change the Standard result now: the reference had nine on 15 December and 1017 eighteen.

**Amazon Ergo counts at mxfp4, mxfp8 and bf16.** The venue names `Amazon-FMR/Ergo`, the MXFP4 release, whose `config.json` gives quant_method mxfp4. Amazon publishes the same model as MXFP8 and BF16 too, both of its quantised releases naming the BF16 repository as their base, so under rule 1.3 only the exact tags count, and the three providers tagged bare fp4 do not. It is Heavy by size, and Amazon's card says it always reasons, so it is never a reference (rule 1.8).

**Nothing published changes.** Placing a model adds it to the tracker's table and takes it off the watchlist. 1214's shadow assessments are published as files from its first window, as 0731's and 1017's were; no figure, page, card or post changes.

### 1.25 Kimi K3.1 Pro the Frontier reference, 15 December 2026

Kimi K3.1 Pro led Kimi K3 on qualifying providers on every census day from 24 November, and completed 20 on the census of 13 December, so under rule 1.6 it is Frontier's reference from that day. Frontier is not published (D58), so there is no parallel period and no conversion ratio: the flag in `candidates.json` moves to it with this record, and the tracker measures Frontier's challengers against it from the next census. Thinking switches off on it through the venue, as the switch test of 9 November showed on 14 of 16 endpoints. It stays pinned at commit `d9e99b0` (section 5.3), with accepted tags mxfp4 and fp4. Kimi K3 stays a candidate. Nothing probed, assessed or published changes, but for the census page, which names each grade's reference.

### 1.26 A run by a member of the reference's announced family, 15 December 2026

Decided on 15 December 2026 (D61), settling open item 14. Section 4.5 of the methodology starts a change of reference when a challenger leads the reference on qualifying providers on 20 census days in a row. It does not say what a run completed during a parallel period starts, nor how to treat a run by a checkpoint that an announced change to the methodology will make a member of the reference's family. Settled here, before any such run is complete, so that it is not decided with figures in view.

- **The rule.** Until the family rule of rule 1.23 takes effect, a run of 20 census days completed by a checkpoint declared in `candidates.json` as a member of the reference's family starts no change of reference. The run is counted and shown as any challenger's, and the tracker labels it. A change already declared under rule 1.21 is not affected: DeepSeek V4.1-Flash-1017 becomes the reference on Friday 8 January 2027, as declared on 24 November.
- **Why.** A second change started under version 1.0 a week before 11 January would have as its outgoing side V4.1-Flash, which stops being the reference on 8 January; and from 11 January the incoming side is bought as part of the reference's family, each provider on the newest member it sells, with no parallel period and no conversion ratio. It would publish a second price and ratio beside the period under way, only for the rule announced on 11 December to end it within days, leaving a conversion ratio nobody could use.
- **If version 1.1 does not take effect.** If methodology 1.1 does not take effect on 11 January 2027, or takes effect without the checkpoint as a member, this rule lapses that day: a run the checkpoint has completed and still holds on that day's census starts a change of reference under section 4.5, declared under rule 1.21 with the period from the next assessment day.
- **Where it applies.** DeepSeek V4.1-Flash-1214 led V4.1-Flash 11 to 9 on the census of 15 December, day 1 of 20 (rule 1.24); leading every census day, it completes 20 on Sunday 3 January 2027. Its run starts no change. A site note dated 16 December says so, and that because 1214 joins the family the figure on 11 January may differ from 1017's own, unlike the expectation in the note of 11 December. Nothing assessed or published changes.

### 1.27 A reply that counts no tokens is not completed, 23 December 2026

Decided on 23 December 2026 (D63). Section 7 of the methodology counts a request as completed when it returns a reply with the provider's count of tokens. It does not say what a count of zero is. Settled here before any window has met one, so that it is not decided with a day's figure in view.

- **The rule.** A reply whose usage counts zero input tokens or zero output tokens is read as having no count, and so as not completed, exactly as a reply with no count at all. It is listed under the Complete test as "no tokens counted", and it gives no credit towards the Reliable test.
- **Why.** Every request sends the frozen test piece, about 7,613 input tokens, and asks for 500 output tokens, so a count of zero describes no reply that was delivered and no price that can be read. Counted as completed, such a reply had its price per token read by dividing the receipt by the count, and the assessor stopped: in a window, that would stop the day's assessment and publication. Read as no count, it is excluded by the test that already deals with replies that do not arrive.
- **The evidence.** Three replies in the off-window readings, which never enter the assessment: on 19 November AtlasCloud returned a full reply on 1017 with zero input tokens counted; on 20 December at 14:05 and on 22 December at 11:15 StepFun's content filter stopped the test piece on 1214 and on 1017 before any reply began, with zero input and zero output tokens counted, nothing charged, and the reason `content_filter`. The report of each of the last two stopped on a division by zero. No window holds such a reply.
- **What changes.** Nothing assessed or published. Every window from 15 October to 22 December was worked out again under the rule: all 150 assessment files are the same as under the assessor before it, and the 113 from launch on 3 November are the same as those published, apart from the times they were written. Off-window reports now run, StepFun counting 2 of 3 requests on 20 December.
- **Where it is written.** `scripts/assess.py`, in `completed`, used by the assessor and by the thinking readings; a site note dated 24 December says so. A sentence making the reading explicit in section 7 is proposed at the next change to the methodology (open item 15).

---

## 2. Daily tracking

Generated automatically into `data/track.md` by `scripts/track.py`. That file
rebuilds the full history from the saved census on every run and computes the
20-day stickiness streak for each challenger. Read it rather than transcribing
counts by hand.

**Counting rule.** Qualifying count means DISTINCT PROVIDERS serving the
checkpoint at an accepted precision. The ranking page in `data/rank/` counts
ENDPOINTS, which is a larger number because several providers list the same
model twice. The selection rule uses providers. Any figure taken from the
ranking page is wrong for this purpose.

### Standard grade, qualifying providers

| Date | GLM-5.3-Flash | DS V4-Flash-0731 | DS V4.1-Flash | gpt-oss-120b |
|---|---|---|---|---|
| 11 Sep | 14 | 11 | 6 | 6 |
| 12 Sep | 15 | 11 | 8 | 6 |
| 13 Sep | 15 | 11 | 8 | 6 |
| 14 Sep | 16 | 12 | 9 | 6 |
| 15 Sep | 16 | 11 | 8 | 6 |
| 16 Sep | 15 | 12 | 9 | 7 |
| 17 Sep | 15 | 12 | 8 | 7 |

Accepted precisions: fp8 for the GLM and DeepSeek models; mxfp4 or fp4 for
gpt-oss-120b.

### Heavy grade, qualifying providers

| Date | GLM-5.3 | GLM-5.2 | DS V4-Pro-0813 | Kimi K2.6 |
|---|---|---|---|---|
| 11 Sep | 13 | not tracked | 8 | precision unresolved |
| 12 Sep | 11 | not tracked | 8 | precision unresolved |
| 13 Sep | 11 | not tracked | 8 | precision unresolved |
| 14 Sep | 12 | not tracked | 8 | precision unresolved |
| 15 Sep | 13 | not tracked | 8 | precision unresolved |
| 16 Sep | 13 | not tracked | 8 | precision unresolved |
| 17 Sep | 13 | 12 | 8 | precision unresolved |

GLM-5.2 added to the candidate set on 17 September after appearing on the
watchlist. Earlier days will populate on the next run, since the tracker
rebuilds from the saved census.

### Reading, 17 September

**No challenger has led either reference on any day.** The stickiness rule has
not come close to triggering in seven days, including a week in which a new
model was released into the Standard band.

**Daily variation is plus or minus one provider.** This is endpoints appearing
and disappearing rather than providers entering or leaving. A 20 consecutive
day requirement absorbs that comfortably, which is the first evidence the rule
produces a stable reference rather than a jittery one. Worth a sentence in the
methodology, because it is the first thing a reader will doubt.

**Standard: the lead is flat, not widening.** GLM-5.3-Flash gained two
providers and gave one back, ending at 15. DeepSeek V4 Flash 0731 gained one
and held it, ending at 12. The gap touched four on 14 and 15 September and is
back to three.

**The slow climb is the thing to watch.** DeepSeek V4 Flash 0731 has added
roughly one provider a week while the reference has added none. At that rate
the gap closes in about three weeks, which would put the stickiness rule to
work in late October, just as the shadow period ends.

**DeepSeek V4.1-Flash is not behaving as a challenger.** It was already in the
census on 11 September at 6 providers, not a new arrival as first thought. It
has oscillated between 8 and 9 since 12 September with no upward trend in five
days, and sits seven behind the reference. Whatever adoption it was going to
get on release, it has had.

**Heavy is stable to the point of stagnation.** GLM-5.3 dipped to 11 mid-week
and recovered to 13, ending where it started. DeepSeek V4 Pro 0813 has not
moved at all in seven days, which suggests a settled panel rather than a
growing one.

**GLM-5.2 at 12 is the Heavy concern.** A superseded model retaining almost the
same panel as its replacement means providers are not migrating. If the Heavy
reference is GLM-5.3 at 13 and its own predecessor sits at 12, the reference is
less secure than the headline gap to DeepSeek suggests.

### Corrections to earlier entries

Figures recorded before 17 September were endpoint counts taken from the
ranking page and were overstated. GLM-5.3-Flash was recorded as 16 on 14
September and 18 on 17 September; the correct qualifying provider counts are
16 and 15. DeepSeek V4 Flash 0731 was recorded as 13 on both dates; the
correct counts are 12 and 12. GLM-5.3 was recorded as 12 then 15; the correct
counts are 12 and 13. Every candidate block in sections 3 to 5 needs the same
correction applied.

### Reading, 2 October

Twenty-two census days, 11 September to 2 October, with no gaps. Figures are
qualifying providers from `data/site/track.json` as generated at 06:11 UTC on
2 October.

**Gap in this record.** Nothing was written here between 17 September and
2 October. A review took place on 25 September but its conclusions were not
recorded at the time, so nothing in this file should be read as a decision
dated 25 September. For the record, the census shows GLM-5.3-Flash ahead of
every Standard challenger on each of the 15 days to 25 September, at 14 against
13 and 13 on that day.

| Grade | Model | 11 Sep | 17 Sep | 25 Sep | 29 Sep | 30 Sep | 1 Oct | 2 Oct |
|---|---|---|---|---|---|---|---|---|
| Standard | GLM-5.3-Flash (reference) | 14 | 15 | 14 | 15 | 15 | 14 | 13 |
| Standard | DeepSeek V4.1-Flash | 6 | 9 | 13 | 15 | 16 | 15 | 15 |
| Standard | DeepSeek V4 Flash 0731 | 11 | 12 | 13 | 13 | 12 | 12 | 12 |
| Heavy | GLM-5.3 (reference) | 13 | 13 | 11 | 11 | 11 | 11 | 11 |
| Heavy | GLM-5.2 | 13 | 12 | 11 | 11 | 11 | 12 | 12 |
| Heavy | DeepSeek V4 Pro 0813 | 8 | 8 | 9 | 10 | 9 | 9 | 9 |
| Frontier | Kimi K3 (reference) | 6 | 7 | 7 | 8 | 9 | 9 | 9 |

**Standard: the reference has been overtaken.** DeepSeek V4.1-Flash has gone
from 6 qualifying providers to 15 in three weeks, peaking at 16 on
30 September. It tied the reference on 29 September and has led on each of the
three days since. GLM-5.3-Flash peaked at 16 on five days in September and is
now at 13, its lowest of the record.

**The 17 September reading of V4.1-Flash was wrong.** It said the model "is not
behaving as a challenger" and that "whatever adoption it was going to get on
release, it has had". It had 9 qualifying providers then and has 15 now.

**Heavy: the reference is being led by the model it supersedes.** GLM-5.2 is at
12 against GLM-5.3 at 11 on 1 and 2 October. It also led on 12 and
13 September. See the amendment to rule 1.4.

**Frontier is one provider short of the launch threshold.** Kimi K3 held 7 from
17 to 28 September, then moved to 8 on 29 September and 9 from 30 September.
Providers at any precision rose from 17 to 19 over the same days. It would need
to reach 10 and hold it for 20 days.

**Native share keeps falling for the older references.** Qualifying providers
as a share of all providers serving the model:

- GLM-5.3-Flash: 14 of 25 on 11 September, 56 per cent. 13 of 32 on 2 October,
  41 per cent
- GLM-5.3: 13 of 27, 48 per cent. Now 11 of 31, 35 per cent
- DeepSeek V4.1-Flash: 15 of 30, 50 per cent
- gpt-oss-120b: 5 of 20, 25 per cent, and exactly at the floor of 5 on all 22
  days

New serving capacity keeps arriving for the older models, and it keeps arriving
below native precision or undeclared.

**Panel overlap between the two leading Standard checkpoints, 2 October.**

- fp8 for both, 9 providers: AtlasCloud, BaseTen, GMICloud, Io Net, Morph,
  NextBit, Novita, SiliconFlow, StreamLake
- fp8 for GLM-5.3-Flash only, 4: Inceptron, Near AI, Phala, Z.AI
- fp8 for DeepSeek V4.1-Flash only, 6: Baidu, CoreWeave, DeepInfra, Makora,
  Parasail, Venice

Nineteen accounts cover both panels in full.

**Posted price context, not an assessment.** Taking each fp8 provider's lowest
posted output price on 2 October, in US dollars per million tokens:

- GLM-5.3-Flash: median 0.45, range 0.28 to 0.70, 13 providers
- DeepSeek V4.1-Flash: median 0.84, range 0.37 to 1.50, 15 providers

A change of reference would move the level by a factor of about 1.9. After
launch the published conversion ratio would carry that step. Before launch
there is nothing to convert, which is the case for settling the reference
first under rule 1.6.

**Corrections to the 17 September tables above.**

- gpt-oss-120b should read 5 on every day from 11 to 17 September. The 6 and 7
  shown were written before the tracker ran with the accepted tags for that
  model
- DeepSeek V4.1-Flash on 17 September reads 9 in the saved census. The 8 shown
  came from an earlier run the same day, before rule 1.5 made a day's census
  immutable

---

## 3. Standard grade candidates

### 3.1 zai-org/GLM-5.3-Flash

- OpenRouter id: `z-ai/glm-5.3-flash`
- Commit hash: `eb9eb208eb0d988989d07a6a12d0fdeb5f52574a`
- Parameters: 321B total (Safetensors), 18B active (model card)
- Native precision: **fp8**. Tensor types F8_E4M3 bulk, with BF16 and F32 components. Card tag: fp8
- Licence: MIT
- Census 17 Sep: 29 providers, 30 endpoints. fp8 18, unknown 8, fp4 3, nvfp4 1. **Qualifying: 15**
- Hugging Face serving partners: Zai, Together, Novita, Fireworks, DeepInfra, Baseten
- Watch: chat template changed at commit `690b705` after release. Template changes are material under the methodology; weight changes have not occurred

### 3.2 deepseek-ai/DeepSeek-V4-Flash-0731

- OpenRouter id: `deepseek/deepseek-v4-flash-0731`
- Commit hash: `7872f01b1d1fe23eabc4c98b48bffcef5a386062`
- Parameters: 304B total (Safetensors, includes DSpark speculative decoding module), 284B main model (technical report), 13B active (technical report, arXiv:2606.19348 abstract)
- Report caveat: the report describes the April preview; the 0731 card states the same structure plus the DSpark module
- Native precision: **fp8**, per card tags. Tensor types BF16, I64, F32, F8_E4M3, I8
- Checked 2 October: `config.json` `quantization_config` gives quant_method "fp8", fmt "e4m3", weight_block_size 128 by 128, with no `expert_dtype` key. Confirms fp8. It does not explain the open question on repository size below
- Licence: MIT
- Census 17 Sep: 27 providers, 29 endpoints. fp8 13, unknown 9, fp4 6, bf16 1. **Qualifying: 12**
- Hugging Face serving partners: Together, Novita, Fireworks, DeepInfra, Baseten, Scaleway
- Alias warning: the undated `deepseek/deepseek-v4-flash` is a separate listing with 16 providers. Not the same product. The hash is the identifier
- Open question: repository is 167 GB against 304B parameters, which does not reconcile at one byte per parameter. Check `config.json` for a `quantization_config` block

### 3.3 openai/gpt-oss-120b

- OpenRouter id: `openai/gpt-oss-120b`
- Commit hash: `b5c939de8f754692c1647ca79fbf85e8c1e70f8a`
- Parameters: 117B total (card and Safetensors agree), 5.1B active (card)
- Native precision: **mxfp4**, not fp8. Expert weights published at four bits, stored as U8; remaining layers BF16. Designed to fit a single 80GB GPU in this form. The automatic "8-bit precision" tag is wrong for this model; the specific `mxfp4` tag governs
- Licence: Apache 2.0
- Census 17 Sep: 20 providers, 24 endpoints. unknown 9, fp4 6, bf16 5, fp8 3, fp16 1. **Qualifying at mxfp4/fp4: 6**
- Hugging Face serving partners: Together, Scaleway, OVHcloud, Nscale, Novita, Groq, Fireworks, Featherless, DeepInfra, Cerebras, Baseten
- Note: providers declaring bf16 are serving an upconverted version, not a shrunk one. Still not the published product
- Sibling: gpt-oss-20b, 21B total, 3.6B active

### 3.4 deepseek-ai/DeepSeek-V4.1-Flash

Card collected on 2 October 2026 from the Hugging Face repository page, its
`config.json` and its commit history. Confirm the commit hash by hand from
Files and versions before it is used as a reference identifier.

**Reading, 15 October 2026.** The commit hash pinned for the reference is
`5254448103b6254fc646dacbca1cbbf20e9216c1`, the head on 15 October, confirmed
by hand. The four commits after `2cba9e4`, all of 12 October, read one by one:
`8b3cec7` and `4dd75a8` change only the maker's example inference code
(`inference/model.py`, `inference/requirements.txt`); `4dd75a8` also adds
Python cache files, which `12b5c3a` deletes; `5254448` adds a `.gitignore`.
None touches the weights, `config.json`, the tokenizer files or the chat
template. Immaterial under the methodology's rule on example code.

- OpenRouter id: `deepseek/deepseek-v4.1-flash`
- Commit hash: `2cba9e42aa026125f3ed06c6d98c1db82f7ca027`, the head on 2 October, "Adding chat template (#68)", shown as one day old
- Commit history: 12 commits. Weights uploaded about 10 September at `678ae2a`. `config.json` unchanged since `517ef62` of the same date
- Parameters: 552B backbone (model card). 763B in the Safetensors box. The difference is not reconciled; `config.json` shows components outside the backbone: Engram embedding tables, a DSpark speculative decoding module and a vision tower
- Active parameters: **8B per token during prefill, 16B during decode** (model card). Standard on either figure
- First candidate to state two active figures. The grade definition needs a line saying which governs. Decode is the larger and is the one that applies to output tokens
- Architecture: MoE, 384 routed experts, 6 per token, 1 shared, 40 layers, hidden 5120. Context 1,048,576. Vision tower of 32 layers; the card is tagged Image-Text-to-Text
- **Native precision: fp8 with fp4 experts.** `config.json` `quantization_config` gives quant_method "fp8", expert_dtype "fp4", weight_block_size 32 by 32, scale_fmt "ue8m0", activation_scheme "dynamic". Base dtype bfloat16. Tensor types BF16, F32, F8_E4M3, I8. Card tags: fp8 and 8-bit precision
- Mixed precision is new in this series. The V4 Flash 0731 config has no `expert_dtype` key
- **Accepted tag: fp8, provisional.** It is the lab's own label for the release and the tag the tracker has counted since 11 September
- Decision needed before this checkpoint could be a reference: whether endpoints tagged bare fp4 are serving the published form, whose experts are fp4, or a four-bit requantisation of the whole model. A separate `nvidia/DeepSeek-V4.1-Flash-NVFP4` repository is listed on Hugging Face, so four-bit tags cannot be assumed to mean the published form. Rule 1.3 does not settle it, because the published format has two bit widths. Two providers are tagged fp4 on 2 October, so the lead does not depend on the answer
- Licence: MIT
- Census 2 Oct: 30 providers, 33 endpoints. By provider: fp8 15, unknown 13, fp4 2, fp32 1 (BaseTen, also listed at fp8). **Qualifying: 15**
- Watch: the head commit adds a chat template file with no change to weights. A template change is material under the methodology, so the hash to pin is the head, not the weights commit. An earlier commit, `dba1be0`, changed prompt encoding for tool namespaces
- Paper: listed on Hugging Face as arXiv 2609.19969, "DeepSeek-V4.1-Flash: Pushing the Limits of KV Cache Compression". Not read
- Correction: this entry previously said the model was first seen between 14 and 17 September. It is in the census from 11 September, the first census day, at 6 qualifying providers. The repository dates from about 10 September

### 3.5 deepseek-ai/DeepSeek-V4.1-Flash-1017

Placed on 17 October 2026, the day of release, as a Standard candidate under the watchlist rule in 1.7 (D3), and added to the probe as a third checkpoint so that its shadow windows build up from the day providers list it at an accepted precision. Collected from the Hugging Face model page, its `config.json`, the Hugging Face API and OpenRouter's listing.

- OpenRouter id: `deepseek/deepseek-v4.1-flash-1017`. Listed on OpenRouter about 08:27 UTC on 17 October, after that day's census; first census day 18 October. OpenRouter's alias `deepseek-flash-latest` points to it
- Commit hash: `1bae0e1088993b9b82de08f59de5be5a34e42170`, the head on 17 October, read through the Hugging Face API. Repository created 02:40 UTC, last modified 05:46 UTC. Confirm by hand from Files and versions before it is used as a reference identifier. **Confirmed by hand on 30 October 2026:** the same full hash, read from the model page, so the weights named here are the ones probed since 18 October
- Described by DeepSeek as "a minor update to DeepSeek-V4.1-Flash", with higher scores on every listed benchmark and shorter replies
- Parameters: 763,205,315,794 in the Safetensors box, the same total as the reference. Active parameters are not stated on the card; the architecture is identical to the reference's, which states 8B during prefill and 16B during decode. **Standard** on either figure
- Architecture, from `config.json`: `deepseek_v41`, 40 layers, hidden 5120, 384 routed experts, 6 per token, 1 shared, vision tower of 32 layers. The same as the reference
- **Native precision: fp8 with fp4 experts,** as the reference: `quantization_config` gives quant_method "fp8", expert_dtype "fp4", weight_block_size 32 by 32, scale_fmt "ue8m0", activation_scheme "dynamic". Tensor types BF16, F32, F8_E4M3, I8
- **Accepted tag: fp8, provisional,** on the same reasoning as the reference (3.4)
- Prompt encoding: no Jinja chat template file. An `encoding/` folder holds a Python reference implementation with tests, and the card points production users to DeepSeek's own encoding library. A change to these files would be material under Rule 5, as a template change is
- Licence: MIT
- OpenRouter, 17 October: one endpoint, DeepSeek's own, precision "unknown", so **qualifying: 0**. Base price $0.15 input and $0.60 output per million, doubled on weekdays from 01:00 to 04:00 and 06:00 to 10:00 UTC. Reasoning optional, not mandatory, so eligible under rule 1.8 on that day's listing
- Why it matters: if it holds more qualifying providers than the reference on any census day, the reference's 20-day run under 1.4 ends; if it leads for 20 consecutive census days, it becomes the reference on the twentieth day under 1.6

### 3.6 deepseek-ai/DeepSeek-V4-Flash (V4 Flash 0423)

Placed 26 October 2026 (rule 1.18).

- OpenRouter id: `deepseek/deepseek-v4-flash`, listed as "DeepSeek V4 Flash 0423", created 24 April 2026. Hugging Face: `deepseek-ai/DeepSeek-V4-Flash`
- Commit hash: not read
- Parameters: 284B total, 13B active (the listing's description, and the V4 model card). **Standard**
- Native precision: "FP4 + FP8 Mixed" for the official weights (V4 model card, framia.converge.ai), the same form as the reference. **Accepted tag: fp8, provisional,** under D5
- Licence: MIT. Thinking can be switched off
- Census 26 Oct: 17 providers, 17 endpoints. fp8 9, unknown 5, fp4 2, mxfp4 1. **Qualifying: 9.** It reached 11 at fp8 in late September

### 3.7 MiniMaxAI/MiniMax-M3

Placed 26 October 2026 (rule 1.18). Open item 8.

- OpenRouter id: `minimax/minimax-m3`, created 31 May 2026. Hugging Face: `MiniMaxAI/Minimax-M3`
- Commit hash: not read
- Parameters: about 428B total, about 23B activated (model card, as mirrored on Dell's Hugging Face hub). **Standard,** 23 per cent below the boundary
- Native precision: not stated on the card. Toolhalla measured the weight files at about 854 GB from the Hugging Face API on 13 June 2026, two bytes a parameter, which is a 16-bit release. **Accepted tag: bf16, provisional.** Nine providers list it at fp8; if MiniMax also publishes an fp8 checkpoint, they qualify and the count is 9, still below the reference
- Licence: MiniMax Community License, custom. Read before relying on it
- Thinking: three modes, enabled, adaptive and disabled, through a `thinking` parameter; not mandatory on the listing
- Census 26 Oct: 12 providers, 13 endpoints. fp8 9, unknown 2, fp4 1. **Qualifying: 0**

### 3.8 XiaomiMiMo/MiMo-V2.6-Flash-RL

Placed 26 October 2026 (rule 1.18).

- OpenRouter id: `xiaomi/mimo-v2.6-flash`, created 21 September 2026. Hugging Face: `XiaomiMiMo/MiMo-V2.6-Flash-RL`
- Commit hash: not read
- Parameters: 309B total, 15B active (the listing's description and vLLM's recipe for it). 48 layers, 256 routed experts, 8 per token. **Standard**
- Native precision: vLLM's recipe says the weights "are stored as mxfp4 and computed as FP8 (block-wise e4m3, 128x128)", and gives the checkpoint as about 173 GB, about 4.5 bits a parameter, so a four-bit release with fp8 parts, as DeepSeek's; another guide says it "ships with FP8 weights". **Accepted tag: fp8, provisional,** by analogy with D5. Its mxfp4 and fp4 endpoints are excluded until `config.json` settles the format
- Thinking can be switched off (`enable_thinking: false`)
- Census 26 Oct: 10 providers, 10 endpoints. fp8 6, fp4 1, bf16 1, mxfp4 1, unknown 1. **Qualifying: 6**

### 3.9 Qwen/Qwen3.5-397B-A17B

Placed 26 October 2026 (rule 1.18).

- OpenRouter id: `qwen/qwen3.5-397b-a17b`, created 16 February 2026. Hugging Face: `Qwen/Qwen3.5-397B-A17B`
- Commit hash: not read
- Parameters: 397B total, 17B activated (model card, as mirrored on Dell's Hugging Face hub). **Standard**
- Native precision: not stated on the card. **Accepted tag: fp8, provisional,** as the other Qwen candidates
- Licence: Apache 2.0. Thinking on by default, switched off with `enable_thinking: false`
- Census 26 Oct: 10 providers, 10 endpoints. unknown 6, fp8 4. **Qualifying: 4.** On the watchlist only through its unknown endpoints (rule 1.18)

### 3.10 MiniMaxAI/MiniMax-M3.1-Flash

Placed 6 November 2026 (rule 1.20).

- OpenRouter id: `minimax/minimax-m3.1-flash`, created 19 October 2026. Hugging Face: `MiniMaxAI/MiniMax-M3.1-Flash`, first committed 23 October
- Commit hash: `ce7f4df87d2e05262f5775f373dac4772f134041` (5 November, evaluation results added; read 6 November)
- Parameters: about 428B total, 23B activated per token (model card). **Standard,** 23 per cent below the boundary, as MiniMax M3
- Architecture: 60 layers, hidden 6144, 128 routed experts with 4 per token and 1 shared; MiniMax Sparse Attention throughout; a speculative decoding head included
- **Native precision: mxfp8, with nvfp4 routed experts.** `config.json` gives quant_method "mxfp8", block size 32, and moe_quant_format "nvfp4-pack-quantized"; base dtype bfloat16. The tag follows the top-level format, as DeepSeek's fp8 with fp4 experts does (section 3.4). **Accepted tags: mxfp8, fp8,** under rule 1.3. Had the experts' format governed, the fp4 providers would count instead: never more than four on any day. Neither choice matters while its thinking is mandatory
- Licence: MiniMax Community License, custom; free for non-commercial use, with conditions on commercial use. Read before relying on it
- **Not eligible as a reference:** thinking is mandatory on the listing, and the model card offers effort levels from low to max with no off setting (rule 1.8)
- Census 6 Nov: 12 providers, 13 endpoints. Providers: unknown 5, fp4 3, fp8 3, fp16 1. **Qualifying: 3**

### 3.11 nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16

Placed 2 December 2026 (rule 1.22).

- OpenRouter id: `nvidia/nemotron-3.5-super-vl`, created 15 October 2026, canonical slug ending `-20261015`. Hugging Face: `nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16`, created 12 October and released 15 October
- Commit hash: `fb0ee0bc6b3f70342afd8d84cb80dbadbaa8a1fe` (last changed 22 October; read 2 December)
- Parameters: 120B total, 12B active (model card); about 124.5B in the weight files, with the vision encoder. 22 of 512 routed experts per token; interleaved Mamba-2, mixture-of-experts and attention layers, with a C-RADIO vision encoder. **Standard,** 60 per cent below the boundary
- Takes text, images and video, and writes text; 1M tokens of context on the listing
- **Native precision: bf16.** `config.json` sets dtype bfloat16 and has no quantization_config. NVIDIA's NVFP4 repository, `nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-NVFP4` (commit `ae13683`), is a quantised release distilled from this one, with weights of its own; providers tagged nvfp4 or fp4 serve that, not this checkpoint (rule 1.22). **Accepted tag: bf16**
- Licence: OpenMDW 1.1, as the repository states. Read before relying on it
- **Eligible under rule 1.8:** thinking optional on the listing, and switched off on the model card by `enable_thinking: false`
- Census 2 Dec: 11 providers, 11 endpoints; by tag nvfp4 4, fp4 4, unknown 2, bf16 1. **Qualifying: 1**

### 3.12 openai/gpt-oss-20b

Placed 2 December 2026 (rule 1.22).

- OpenRouter id: `openai/gpt-oss-20b`, listed since the first census on 11 September. Hugging Face: `openai/gpt-oss-20b`
- Commit hash: `6cee5e81ee83917806bbde320786a8fb61efebee` (last changed 26 August 2025; read 2 December 2026)
- Parameters: 21B total, 3.6B active (model card); 24 layers, 32 experts with 4 per token. **Standard**
- **Native precision: mxfp4,** from `config.json`: quant_method mxfp4, with attention, the router, the embeddings and the output head left unquantised, as gpt-oss-120b. **Accepted tags: mxfp4, fp4,** under rule 1.3
- Licence: Apache 2.0
- **Not eligible as a reference:** thinking is mandatory on the listing, and the model card offers reasoning levels low, medium and high with no off setting (rule 1.8)
- Census 2 Dec: 9 providers, 11 endpoints; by tag fp4 5, unknown 3, bf16 2, fp8 1. **Qualifying: 5,** the most on any census day; first five on 24 November

### 3.13 deepseek-ai/DeepSeek-V4.1-Flash-1214

Placed 15 December 2026 (rule 1.24), and added to the probe as a fourth checkpoint.

- OpenRouter id: `deepseek/deepseek-v4.1-flash-1214`, listed at 12:23 UTC on 14 December; first census day 15 December. The venue describes it as DeepSeek's December 14 update for coding agents and computer use. Hugging Face: `deepseek-ai/DeepSeek-V4.1-Flash-1214`, repository created 12 December, last modified 15:00 UTC on 14 December
- Commit hash: `1589ebaad349c28fa53ee02584ff0b48c1728522`, the head on 15 December, read through the Hugging Face API. Confirm by hand from Files and versions before it is used as a reference identifier
- Described by DeepSeek as "an upgraded release building on DeepSeek-V4.1-Flash and DeepSeek-V4.1-Flash-1017"
- Parameters: 763,205,315,794 in the weight files, the same total as V4.1-Flash and 1017; 8B active during prefill and 16B during decode, as theirs. **Standard**
- Architecture: `config.json` is the same file as 1017's, `deepseek_v41`. `tokenizer.json` and `tokenizer_config.json` are the same files too. All 48 weight files differ from 1017's, so it is a new checkpoint
- **Native precision: fp8 with fp4 experts,** the same `quantization_config` as 1017's. **Accepted tag: fp8, provisional,** on the same reasoning as the reference (3.4)
- Prompt encoding: its `encoding/` folder and `chat_template.jinja` differ from 1017's, in how tool results, content blocks and image placeholders are written, with a guard on the spans of special tokens that the code says leaves the prompt text unchanged. The test piece is a single plain message, so its input count should match 1017's; the shadow windows show whether it does
- Licence: MIT
- **Eligible under rule 1.8:** thinking optional on the listing, with "none" among the efforts
- DeepSeek's own listing on the venue: $0.30 input and $1.20 output per million on weekdays from 01:00 to 04:00 and 06:00 to 10:00 UTC, $0.15 and $0.60 at other hours and at weekends, the same schedule as its listing for 1017 on 13 December. On 15 December DeepSeek no longer listed 1017 itself
- Census 15 Dec: 22 providers, 28 endpoints; by tag unknown 13, fp8 12, fp4 2, mxfp4 1. **Qualifying: 11,** against the reference's 9 and 1017's 18. Featherless listed it in place of V4.1-Flash and 1017 that day

### 3.14 Qwen/Qwen4-35B-A3B

Placed 15 December 2026 (rule 1.24).

- OpenRouter id: `qwen/qwen4-35b-a3b`, created 4 December 2026. Hugging Face: `Qwen/Qwen4-35B-A3B`, created 3 December, last modified 8 December
- Commit hash: `c93e56b88723044caa5fb44d752795e41f7a0cc8` (read 15 December). The FP8 release, `Qwen/Qwen4-35B-A3B-FP8`: `96ea0a8503cae69ab63ba4710bce595e50d2998e`
- Parameters: 35B with 3B activated, plus a 20B n-gram embedding and 2B for multi-token prediction (model card); 56.8B in the weight files. **Standard** on any reading: even with the whole n-gram table counted as active, 23B
- Architecture: `qwen4_moe`, 40 layers, hidden 2048, 256 experts with 8 per token, with a vision encoder; 1M tokens of context
- **Native precision: bf16.** `config.json` has no quantization_config and the weights are BF16. Qwen's FP8 release is the same weights quantised in blocks of 128 by 128 (rule 1.24). **Accepted tags: bf16, fp8,** under rule 1.3
- Licence: Apache 2.0
- **Eligible under rule 1.8:** thinking optional on the listing, with "none" among the efforts; the model card switches it off with `reasoning_effort="off"` or `enable_thinking=False`
- Census 15 Dec: 12 providers, 14 endpoints; by tag fp8 8, fp4 3, int4 1, bf16 1, unknown 1. **Qualifying: 7;** first five at fp8 on 8 December

---

## 4. Heavy grade candidates

### 4.1 zai-org/GLM-5.3

- OpenRouter id: `z-ai/glm-5.3`
- Commit hash: `aca966e4e02791568aa6a4ced368624b3d897f42`
- Parameters: 753B total (Safetensors), 40B active (GLM-5 announcement: GLM-5 scales from 355B/32B active to 744B/40B active)
- Discrepancy: card shows 753B total against 744B announced. Presumably a later revision within the series. Record both
- Native precision: **fp8**, per card tag. Tensor types BF16, F8_E4M3, F32
- Licence: `glm-5.3` custom, not MIT. Read before relying on it; restrictive terms could limit panel growth
- Census 17 Sep: 29 providers, 33 endpoints. fp8 15, unknown 10, fp4 7, nvfp4 1. **Qualifying: 13**
- Note: same base model as GLM-5.2; gains from post-training only

### 4.2 deepseek-ai/DeepSeek-V4-Pro-0813

- OpenRouter id: `deepseek/deepseek-v4-pro-0813`
- Commit hash: `72e1d3230f6c080a530b0a1d46f8eb4602340597`
- Parameters: 1.7T total (Safetensors, includes DSpark module), 1.6T main model, 49B active (technical report)
- Native precision: **fp8**, per card tags. Tensor types BF16, I64, F32, F8_E4M3, I8
- Licence: MIT
- Census 17 Sep: 20 providers, 22 endpoints. unknown 10, fp8 8, fp4 4. **Qualifying: 8**
- Alias warning: undated `deepseek/deepseek-v4-pro` is a separate listing with 15 providers

### 4.3 moonshotai/Kimi-K2.6

- OpenRouter id: `moonshotai/kimi-k2.6`
- Commit hash: `7eb5002f6aadc958aed6a9177b7ed26bb94011bb`
- Parameters: 1T total, 32B active (Model Summary table)
- Architecture: MoE, 384 routed experts, 8 per token, 1 shared, 61 layers.
  Context 262,144. Vision encoder 27 layers
- **Native precision: int4.** config.json quantization_config gives type
  "int", num_bits 4, format "pack-quantized", group_size 32, symmetric. Base
  dtype bfloat16
- Unquantised per the ignore list: self-attention, shared experts, dense MLP
  projections, lm_head, vision tower, mm projector
- **Accepted tag: int4 only.** Endpoints tagged fp4 are serving a form the lab
  did not publish, and are excluded under rule 1.3
- Licence: modified-mit. Read it
- Architecture note: the text config declares `DeepseekV3ForCausalLM` and ships
  DeepSeek's modelling files. K3, three weeks later, uses Moonshot's own
  `KimiLinearForCausalLM` with Kimi Delta Attention. A genuine generational
  break, and the likely reason the two panels differ so much: providers had
  DeepSeek V3 tooling ready for K2.6 and needed new work for K3
- Outstanding: config.json commit `2755962`, "support-transformers-inference",
  was made after release. Check whether it touched weights or only loading
  code. Weights change triggers rollover; loading code does not
- Grade: Heavy at 32B active, 7 per cent above the boundary, inside the 20 per
  cent review trigger

### 4.4 zai-org/GLM-5.1

Placed 26 October 2026 (rule 1.18).

- OpenRouter id: `z-ai/glm-5.1`, created 7 April 2026. Hugging Face: `zai-org/GLM-5.1`
- Commit hash: not read
- Parameters: 744B total, 40B active (vLLM's recipe for it: "a refreshed version of GLM-5"). **Heavy**
- Native precision: "Both BF16 and native FP8 checkpoints are published" (vLLM), the FP8 one as `zai-org/GLM-5.1-FP8`. **Accepted tag: fp8, provisional,** as GLM-5.2 and GLM-5.3
- Census 26 Oct: 13 providers, 13 endpoints. fp8 11, unknown 2. **Qualifying: 11,** against the Heavy reference GLM-5.2's 12: a superseded model one provider behind, which bears on tripwire 7

### 4.5 zai-org/GLM-5

Placed 26 October 2026 (rule 1.18).

- OpenRouter id: `z-ai/glm-5`, created 11 February 2026. Hugging Face: `zai-org/GLM-5`
- Commit hash: not read
- Parameters: 744B total, 40B active (a guide to GLM-5-FP8, which also gives 753B, as GLM-5.3's card does). **Heavy**
- Native precision: an official FP8 checkpoint, `GLM-5-FP8`, is published. **Accepted tag: fp8, provisional,** as the family
- Licence: MIT, per the same guide
- Census 26 Oct: 8 providers, 9 endpoints. fp8 7, unknown 2. **Qualifying: 7**

### 4.6 deepseek-ai/DeepSeek-V4-Pro (V4 Pro 0423)

Placed 26 October 2026 (rule 1.18).

- OpenRouter id: `deepseek/deepseek-v4-pro`, listed as "DeepSeek V4 Pro 0423", created 24 April 2026. Hugging Face: `deepseek-ai/DeepSeek-V4-Pro`. The alias warning in 4.2 refers to it
- Commit hash: not read
- Parameters: 1.6T total, 49B active (the listing's description and the V4 model card). **Heavy**
- Native precision: "FP4 + FP8 Mixed" (V4 model card). **Accepted tag: fp8, provisional,** as 0813
- Licence: MIT
- Census 26 Oct: 15 providers, 16 endpoints. fp8 8, unknown 5, fp4 2. **Qualifying: 8**

### 4.7 deepseek-ai/DeepSeek-V3.2

Placed 26 October 2026 (rule 1.18).

- OpenRouter id: `deepseek/deepseek-v3.2`, created 1 December 2025. Hugging Face: `deepseek-ai/DeepSeek-V3.2`
- Commit hash: not read
- Parameters: 671B total, 37B active, the DeepSeek-V3 architecture it keeps, with DeepSeek Sparse Attention added (V3 technical report; not re-read on 26 October). **Heavy**
- Native precision: fp8, as the V3 series was published. **Accepted tag: fp8, provisional**
- Thinking optional
- Census 26 Oct: 11 providers, 11 endpoints. unknown 6, fp8 4, fp4 1. **Qualifying: 4.** On the watchlist only through its unknown endpoints (rule 1.18)

### 4.8 moonshotai/Kimi-K2.7-Code

Placed 26 October 2026 (rule 1.18).

- OpenRouter id: `moonshotai/kimi-k2.7-code`, created 12 June 2026. Hugging Face: `moonshotai/Kimi-K2.7-Code`
- Commit hash: not read
- Parameters: 1T total, 32B activated, 384 experts with 8 selected (release report, AI Weekly). **Heavy,** at 32B inside the review band, as Kimi K2.6
- Native precision: "native INT4 quantization" (same report); third parties publish BF16 and NVFP4 conversions. **Accepted tag: int4, provisional,** as K2.6
- Licence: Modified MIT
- **Not eligible as a reference:** thinking is mandatory on the listing (rule 1.8)
- Census 26 Oct: 11 providers, 12 endpoints. int4 5, fp8 3, unknown 2, fp4 1. **Qualifying: 5**

### 4.9 google/gemma-4-31B-it

Placed 26 October 2026 (rule 1.18).

- OpenRouter id: `google/gemma-4-31b-it`, created 2 April 2026. Hugging Face: `google/gemma-4-31B-it`
- Commit hash: not read
- Parameters: 30.7B, dense, so every parameter is active (the listing's description). **Heavy,** 2 per cent above the boundary, inside the review band (rule 1.18)
- Native precision: bf16, as Gemma 4 26B A4B. **Accepted tag: bf16, provisional**
- Thinking configurable, off by default
- Census 26 Oct: 12 providers, 15 endpoints. fp4 5, unknown 3, fp8 3, bf16 2. **Qualifying: 2**

### 4.10 Amazon-FMR/Ergo

Placed 15 December 2026 (rule 1.24).

- OpenRouter id: `amazon/ergo-1.0`, created 1 December 2026. Hugging Face: `Amazon-FMR/Ergo`, the MXFP4 release, created 23 November, last modified 4 December; released 1 December
- Commit hash: `6c3135eb42c8ef2ae46eb693e1a503f57432ff26` (read 15 December). The MXFP8 release, `Amazon-FMR/Ergo-mxfp8`: `b6194d88041d5270a533cafe46c3855cdc378edb`; the BF16 release, `Amazon-FMR/Ergo-bf16`: `173c7520f36aca27fd694aeb5835c42b1a182827`
- Parameters: 1.1T total, 55B active (model card); 256 routed experts with 8 per token and 1 shared, 64 layers, hidden 8192; 1M tokens of context; text only. **Heavy**
- **Native precision: mxfp4,** from `config.json` (quant_method mxfp4), with MXFP8 and BF16 releases of the same model, both quantised releases naming the BF16 repository as their base. **Accepted tags: mxfp4, mxfp8, bf16;** bare fp4 does not count, since the maker publishes more than one format (rule 1.3)
- Licence: Amazon Ergo Open-Weights License. Read before relying on it
- **Not eligible as a reference:** thinking is mandatory on the listing, and the model card says Ergo always reasons (rule 1.8)
- Census 15 Dec: 14 providers, 17 endpoints; by tag mxfp4 11, fp4 3, unknown 3. **Qualifying: 9;** first five at mxfp4 on 5 December

---

## 5. Frontier grade, under observation

### 5.1 moonshotai/Kimi-K3

- OpenRouter id: `moonshotai/kimi-k3`
- Commit hash: `c5d1dd4c428bd1ce8b88c5044f3b6ccde9e3b721` (config.json, initial commit)
- Parameters: 2.8T total, 104B active (technical report abstract, arXiv)
- Architecture: 896 routed experts, 16 per token, 2 shared, 93 layers, hidden
  7168. Context 1,048,576. Kimi Delta Attention on most layers with full
  attention every fourth. Native vision encoder, 27 layers
- **Native precision: mxfp4.** config.json gives format
  "mxfp4-pack-quantized", type "float", num_bits 4, group_size 32, symmetric.
  Base dtype bfloat16. Routed experts only
- Unquantised per the ignore list: self-attention, shared experts, dense MLP
  projections, lm_head, vision tower, mm projector
- **Accepted tags: mxfp4, fp4**, under rule 1.3
- Licence: kimi-k3 custom. Read it
- Thinking: the model card says "Kimi K3 always has thinking enabled", with effort "low", "high" or "max"; the listing says it can be switched off (rule 1.20, open item 12)
- The repository has moved on from the recorded hash: README changes and evaluation results, and an update to `encoding_k3.py` on 20 August (rule 1.20, open item 13)
- The "8-bit precision" page tag is wrong; config.json governs
- Closed premium evidence: the K3 report concedes K3 trails Claude Fable 5 and
  GPT-5.6 Sol while outperforming other open and proprietary models. The market
  prices that gap at roughly 3.3 times, $15 against $50

### 5.2 qwen/qwen3.8-2.4t-a95b

- Census 17 Sep: 7 providers, 7 endpoints. unknown 5, fp8 1, fp4 1. **Largest single-precision group: 1**
- All three price points identical at $6.00, which is unusual and worth understanding before this model is ever used


### 5.3 moonshotai/Kimi-K3.1-Pro

Placed 6 November 2026 (rule 1.20).

- OpenRouter id: `moonshotai/kimi-k3.1-pro`, created 23 October 2026, canonical slug `moonshotai/kimi-k3.1-pro-20261023`. Hugging Face: `moonshotai/Kimi-K3.1-Pro`, first committed 2 November
- Commit hash: `d9e99b0792a5e93b78ea9bea62a68167e36ddd9e` (5 November, an update to `encoding_k3.py` three days after the initial commit `6d0a020`; read 6 November)
- Parameters: 2.8T total, 104B activated (model card). **Frontier.** Post-trained from Kimi K3; a new release, not a new version of K3 (methodology section 4.5)
- Architecture: K3's experts unchanged (896 routed, 16 per token, 2 shared, 93 layers, hidden 7168), but K3's full-attention layers are replaced by 24 layers of gated DeepSeek Sparse Attention, for long contexts (model type `kimi_k31`). The weights hold about 179M more 16-bit parameters than K3's, and the same 4-bit expert weights
- **Native precision: mxfp4.** `config.json` gives format "mxfp4-pack-quantized", type "float", num_bits 4, group_size 32, through compressed-tensors; base dtype bfloat16; routed experts only, as K3. **Accepted tags: mxfp4, fp4,** under rule 1.3. The page's "8-bit precision" tag is wrong, as on K3
- Licence: Kimi K3.1-Pro License, word for word K3's apart from the name
- Thinking: not mandatory on the listing, with "none" among the efforts; the model card gives effort "low", "high" or "max" only (rule 1.20, open item 12)
- Census 6 Nov: 16 providers, 23 endpoints. Providers: fp4 5, mxfp4 5, unknown 4, bf16 1, fp8 1. **Qualifying: 10,** against K3's 11; 8 on 5 November
- **Frontier's reference from the census of 13 December 2026** (rule 1.25), having led Kimi K3 on every census day from 24 November; 14 qualifying providers against K3's 10 on 15 December
---

## 6. Closed models, for the premium series only

Nine Anthropic models appear at exactly five providers each with every endpoint marked unknown. One seller reselling through five channels, not five sellers. Never entered into an assessment; recorded as list prices for the closed premium series.

17 September: Opus family $25.00, high $27.50. Fable 5 $50.00, high $55.00. Sonnet family present. Against Kimi K3 at a $15.00 median, the closed frontier carries roughly a 67 per cent premium over the open frontier. Against the Standard band at around $0.50, the ratio is fifty to one.

---

## 7. Precision vocabulary observed

Maintained because the taxonomy is growing, which makes the declaration requirement harder for providers to satisfy and more valuable when they meet it.

| Tag | Meaning | Notes |
|---|---|---|
| `bf16` | 16-bit brain float | Native for older dense models; an upconversion for models published at lower precision |
| `fp16` | 16-bit float | Rare |
| `fp8` | 8-bit float | Native for GLM-5 series and DeepSeek V4 series |
| `mxfp4` | Microscaling 4-bit | Native for gpt-oss |
| `nvfp4` | Nvidia 4-bit, Blackwell | New; first seen on GLM models this week |
| `fp4` | 4-bit float, unspecified variant | Ambiguous; may or may not equal mxfp4 or nvfp4 |
| `int4` | 4-bit integer | Seen on Kimi |
| `unknown` | Not declared | Excluded under the methodology |

The ambiguity of bare `fp4` is a live problem for gpt-oss, whose native format is mxfp4. Decide before launch whether `fp4` on that model counts as native or is excluded, and write the decision into the methodology.

---

## 8. Open items

1. Settled 15 October: the DeepSeek V4.1-Flash commit hash, `5254448`
   (section 3.4). The fp4 question is settled by D5 (rule 1.7)
2. Settled 14 October: the larger active figure governs (D5, rule 1.7)
3. Settled 14 October: the amended launch threshold (D3, rule 1.7)
4. Resolve whether the Qwen 27B models are dense; if so, record the soft-edge
   finding properly
5. Read the GLM-5.3, Kimi K2.6 and Kimi K3 licences
6. Check whether Kimi K2.6 config commit `2755962` touched weights
7. Reconcile the DeepSeek V4 Flash 167 GB against 304B parameters. Its
   `config.json` has no key that explains it (section 3.2)
8. Settled 26 October: Minimax M3 examined and placed in Standard (section 3.7)
9. Add to the methodology: the once-per-day census rule (1.5), the launch
   threshold and maintenance floor (1.4), and reference selection before first
   publication (1.6); done in methodology 0.9, 20 October
10. Before methodology 1.0: whether a provider's lower-priority tier, such as
    DeepInfra's "flex", is the same product; whether the venue request should
    also carry the model maker's own switch for thinking; whether the test piece
    needs protecting against caching that ignores the unique first line. The
    promised cryptographic timestamp was built on 21 October (rule 1.13)
11. Confirm from `config.json` the native precision of the ten models placed on
    26 October, and read their commit hashes, before any is probed or could
    become a reference (rule 1.18)
12. Before D7 is reconsidered in November: send one request each to Kimi K3
    and Kimi K3.1 Pro through the venue with thinking switched off, and record
    whether thinking comes back. The listing says it can be switched off;
    Moonshot's model cards say it cannot (rule 1.20)
13. Kimi K3's repository has changed since its recorded hash `c5d1dd4`,
    including `encoding_k3.py` on 20 August. Read the change before Frontier is
    probed, and re-pin if the chat template changed (rule 1.20)
14. Settled 15 December: a run that DeepSeek V4.1-Flash-1214 completes before
    11 January 2027, when rule 1.23 makes it a member of the reference's family,
    starts no change of reference (rule 1.26, D61)
15. At the next change to the methodology, write rule 1.27's reading into
    section 7: a reply that counts zero input or zero output tokens is not
    completed

---

## 9. GPU-hour futures

**Corrected 13 November 2026.** This section said, from 20 October, that the
two contracts below had been "trading since 5 October 2026", and it recorded
settlement prices for 19 October. Both were wrong. The contracts have never
been listed. CME's revised notice, SER 9785R of 25 September 2026, says the
Exchange will list them "pending all relevant CFTC regulatory review periods"
and that it "will further advise regarding the specific effective date"; its
table gives the initial listing as "TBD". NYMEX submitted them for approval
under CFTC Regulation 40.3 (submission 26-370). The review was extended to
9 November 2026, and on 4 November NYMEX consented, at the Commission's
request, to a further 60-day extension, to 8 January 2027. A contract that has
not been listed has no settlement prices, so the figures recorded for 19
October were not CME settlements. Their source cannot now be traced; they are
withdrawn and are not to be used, nor the reading drawn from them. The error
was ours: the launch date announced in August was recorded as fact without
checking that the listing had happened. Hunterson's own figures never relied
on them: no assessment, published page or derived figure used these contracts.

**What CME has proposed** (notice SER 9785 of 11 August 2026, revised by SER
9785R of 25 September 2026, and NYMEX's filing with the CFTC):

- **Contracts.** Silicon Data H100 Rental Index Futures (CME Globex code GPU1)
  and Silicon Data B200 Rental Index Futures (GPU2), to be listed by NYMEX once
  the CFTC's review ends, monthly contracts listed 36 months ahead
- **Underlying.** Silicon Data's daily on-demand rental index for each chip
- **Unit.** 730 GPU-hours per contract; quoted in US dollars per GPU-hour;
  minimum price step $0.01, which is $7.30 per contract
- **Settlement.** Cash, against the arithmetic average of the daily index over
  every business day of the contract month. Trading would end on the month's
  last business day
- **Status on 13 November 2026.** Not listed and not traded. The CFTC's review
  runs to 8 January 2027; reports of the extension say its questions concern
  how the underlying rental prices are formed and whether few participants
  could move the index. Check CME's notices again after 8 January
- **Why it matters here.** The question the review turns on, whether a price
  formed in private deals can be checked from outside, is the one Hunterson's
  receipts and fingerprints answer for the token. The derived series will cite
  the contracts in commentary only once they list, as rule 1.16 already
  provides
