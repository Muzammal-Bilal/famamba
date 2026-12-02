**Table 5. Ablations. Each variant differs from the complete model in exactly one respect.**

| Study | Variant | MSE | MAE | PBSE high | HFRR high | Delta % |
| --- | --- | --- | --- | --- | --- | --- |
| bands | 4 bands | 0.433 | 0.438 | 1.281 | 0.280 | 0.670 |
| bands | 3 bands | 0.431 | 0.438 | 1.321 | 0.324 | 0.170 |
| bands | 1 band | 0.423 | 0.430 | 1.260 | 0.261 | -1.620 |
| decomp | band widths fixed at initialisation | 0.430 | 0.437 | 1.307 | 0.309 | -0.100 |
| decomp | band centres fixed at the periodogram initialisation | 0.429 | 0.437 | 1.302 | 0.305 | -0.260 |
| decomp | fixed moving-average trend/seasonal split (Autoformer-style) | 0.427 | 0.434 | 1.270 | 0.276 | -0.580 |
| decomp | no decomposition; a single branch over the raw signal | 0.425 | 0.429 | 1.289 | 0.308 | -1.100 |
| decomp | top-k FFT component selection (FEDformer-style) | 0.419 | 0.433 | 1.316 | 0.323 | -2.580 |
| direction | bidirectional scan | 0.423 | 0.435 | 1.317 | 0.319 | -1.620 |
| lookback | lookback 48 | 0.466 | 0.454 | 1.322 | 0.325 | 8.250 |
| lookback | lookback 336 | 0.421 | 0.435 | 1.206 | 0.216 | -2.140 |
| lookback | lookback 192 | 0.418 | 0.425 | 1.249 | 0.256 | -2.740 |
| poles | complex poles with the textbook ZOH, so Omega = Delta * omega | 0.454 | 0.444 | 1.321 | 0.323 | 5.520 |
| poles | real diagonal A (Mamba's S6) in every band branch | 0.438 | 0.443 | 1.274 | 0.279 | 1.730 |
| poles | complex poles not tied to the band centres | 0.431 | 0.435 | 1.306 | 0.308 | 0.340 |
| poles | pole angles fixed at initialisation rather than learned | 0.430 | 0.437 | 1.302 | 0.305 | 0.000 |
| poles | complete model | 0.430 | 0.438 | 1.308 | 0.311 | 0.000 |
| spectral | L2 rather than L1 on the magnitude difference | 0.495 | 0.479 | 1.581 | 0.578 | 15.100 |
| spectral | spectral loss without per-band energy normalisation | 0.455 | 0.455 | 1.381 | 0.382 | 5.760 |
| spectral | spectral weight 0.5 | 0.452 | 0.457 | 1.629 | 0.630 | 5.080 |
| spectral | spectral weight 0.2 | 0.423 | 0.434 | 1.370 | 0.376 | -1.640 |
| spectral | spectral weight 0.05 | 0.421 | 0.433 | 1.265 | 0.267 | -2.020 |
| spectral | plain MSE, no spectral-consistency term | 0.412 | 0.429 | 1.214 | 0.216 | -4.090 |
| tokenisation | channel-independent tokenisation | 0.399 | 0.403 | 1.063 | 0.277 | -7.300 |
