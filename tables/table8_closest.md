**Table 8. The most closely related methods, by where frequency information enters and what happens to the transition poles.**

| Study | Where frequency information enters | Transition poles |
| --- | --- | --- |
| Mamba / S6 [@gu2024mamba] | Nowhere; a time-domain selective recurrence | Real, from the S4D-Real initialisation |
| DecMamba [@zhang2025decmamba] | Adaptive moving-average split before the backbone | Real; both components use stock blocks |
| KARMA [@ye2025karma] | Wavelet and time-channel split before the backbone | Real; unchanged from Mamba |
| FLDmamba [@zhang2026fldmamba] | Fourier and Laplace views of the representation | Real; the views inform features, not poles |
| AdaMamba [@jiang2026adamamba] | Inside the state update, as a time-frequency gate | Real gate; rotation enters through the input term |
| Recency and over-smoothing [@wang2025oversmoothing] | Analysis only; no architecture change here | Shows the response vanishes at high frequency |
| Spectral bias in diagonal SSMs [@solozabal2025spectral] | Initialisation spread around the unit circle | Complex, but placed once and time-invariant |
| Tuning frequency bias [@yu2025frequency] | A global scaling of the transfer function | Rescaled, not matched to any band |
| FAMamba (this paper) | A learned split, and the poles of each branch | Complex, tied to the band centre during training |
