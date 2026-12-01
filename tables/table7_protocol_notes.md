**Legend for Table 7: why each published/measured pair is not a like-for-like comparison.**

| Key | Protocol difference |
| --- | --- |
| P1 | Published run uses the authors' per-dataset hyperparameters, full-length epochs on GPU and their own iTransformer implementation; ours uses one shared configuration under the reduced CPU budget of Section 4.2. |
| P2 | Published run uses a 3-layer channel-independent PatchTST with per-dataset patch length and full-length training; ours is a reimplementation with shared hyperparameters and the reduced budget. |
| P3 | Published run tunes the moving-average kernel per dataset and trains to convergence; ours uses the shared kernel and budget. DLinear is the closest to comparable because it converges in few steps. |
| P4 | Published run uses the authors' encoder-decoder with label tokens and full-length training; ours is a reimplementation under the shared budget. |
