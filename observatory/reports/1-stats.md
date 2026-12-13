# Round 1 · Statistical design review

The supplied prototype and prior calendar analysis were summaries only. I froze [the statistical protocol](../docs/protocol.md) before reviewing station outcomes and sent numeric definitions to the calendar reviewer.

I retrieved the [NIST outlier chapter](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35h.htm) and [scale chapter](https://www.itl.nist.gov/div898/handbook/eda/section3/eda356.htm) on 2026-12-13 UTC. NIST reports the Iglewicz–Hoaglin modified score using 0.6745, approximately 1/1.4826, and flags absolute scores above 3.5 for investigation. This does not validate that threshold on nonstationary electromagnetic data. [Holm (1979)](https://www.jstor.org/stable/4615733) returned a challenge page and [Benjamini and Hochberg (1995)](https://doi.org/10.1111/j.2517-6161.1995.tb02031.x) returned HTTP 403 at the publisher. Use these as bibliographic pointers only.

## Calendar audit

I enumerated all 780 civil targets using Python dates. Both sides of each weekly pair must be inside 1961–2025 and outside day = month. There are 779 eligible targets and 3,114 complete pairs. The left boundary removes all four pairs for January 1, 1961. The right boundary removes two for December 12, 2025. Enforcing same calendar year instead gives 715 and 2,730. Excluding a ±1 day buffer around repeated dates gives 779 and 2,888. None establishes the supplied 776 and 3,022 without further exclusion rules. The space reviewer will test lunar coincidence on the explicitly defined population. Do not optimize exclusions to reproduce a prior total.

Next steps include testing zero MAD, eligibility, half-open intervals and missingness on constructed fixtures, then applying the protocol only at the resolution supported by retrieved data.
