**Table 5. Ablations. Each variant differs from the complete model in exactly one respect.**

| Study | Variant | MSE | MAE | PBSE high | HFRR high | Delta MSE vs full | Delta % | Cells |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bands | 3 bands | 0.434 | 0.440 | 1.293 | 0.296 | -0.015 | -3.260 | 1 |
| bands | 1 band | 0.418 | 0.427 | 1.274 | 0.276 | -0.031 | -6.950 | 1 |
| bands | 4 bands | 0.413 | 0.428 | 1.246 | 0.248 | -0.036 | -7.940 | 1 |
| decomp | band widths fixed at initialisation | 0.451 | 0.452 | 1.338 | 0.343 | 0.001 | 0.300 | 1 |
| decomp | band centres fixed at the periodogram initialisation | 0.448 | 0.452 | 1.337 | 0.342 | -0.001 | -0.210 | 1 |
| decomp | no decomposition; a single branch over the raw signal | 0.423 | 0.429 | 1.296 | 0.318 | -0.026 | -5.750 | 1 |
| decomp | fixed moving-average trend/seasonal split (Autoformer-style) | 0.423 | 0.433 | 1.256 | 0.266 | -0.026 | -5.800 | 1 |
| decomp | top-k FFT component selection (FEDformer-style) | 0.421 | 0.431 | 1.289 | 0.294 | -0.029 | -6.350 | 1 |
| direction | bidirectional scan | 0.428 | 0.437 | 1.266 | 0.270 | -0.021 | -4.750 | 1 |
| lookback | lookback 48 | 0.465 | 0.452 | 1.307 | 0.311 | 0.016 | 3.510 | 1 |
| lookback | lookback 192 | 0.423 | 0.426 | 1.270 | 0.275 | -0.026 | -5.890 | 1 |
| lookback | lookback 336 | 0.414 | 0.432 | 1.214 | 0.225 | -0.035 | -7.850 | 1 |
| poles | complex poles with the textbook ZOH, so Omega = Delta * omega | 0.455 | 0.446 | 1.330 | 0.331 | 0.006 | 1.370 | 1 |
| poles | complex poles not tied to the band centres | 0.452 | 0.445 | 1.338 | 0.338 | 0.003 | 0.640 | 1 |
| poles | complete model | 0.449 | 0.452 | 1.337 | 0.341 | 0.000 | 0.000 | 1 |
| poles | pole angles fixed at initialisation rather than learned | 0.449 | 0.452 | 1.338 | 0.343 | -0.000 | -0.020 | 1 |
| poles | real diagonal A (Mamba's S6) in every band branch | 0.425 | 0.433 | 1.276 | 0.279 | -0.024 | -5.320 | 1 |
| spectral | L2 rather than L1 on the magnitude difference | 0.502 | 0.484 | 1.581 | 0.579 | 0.053 | 11.880 | 1 |
| spectral | spectral weight 0.5 | 0.461 | 0.462 | 1.668 | 0.670 | 0.012 | 2.650 | 1 |
| spectral | spectral loss without per-band energy normalisation | 0.460 | 0.460 | 1.387 | 0.389 | 0.011 | 2.390 | 1 |
| spectral | spectral weight 0.2 | 0.450 | 0.447 | 1.437 | 0.440 | 0.000 | 0.080 | 1 |
| spectral | plain MSE, no spectral-consistency term | 0.438 | 0.443 | 1.241 | 0.245 | -0.011 | -2.480 | 1 |
| spectral | spectral weight 0.05 | 0.429 | 0.443 | 1.301 | 0.305 | -0.020 | -4.510 | 1 |
| tokenisation | channel-independent tokenisation | 0.400 | 0.403 | 1.032 | 0.255 | -0.049 | -10.950 | 1 |
