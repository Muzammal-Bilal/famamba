**Table 4. Per-band spectral error and high-frequency retention ratio, averaged over horizons.**

| Dataset | Model | PBSE trend | PBSE low | PBSE mid | PBSE high | HFRR high |
| --- | --- | --- | --- | --- | --- | --- |
| ETTh1 | DLinear | 0.281 | 0.554 | 0.868 | 1.025 | 0.104 |
|  | Autoformer | 0.348 | 0.970 | 1.065 | 1.029 | 0.037 |
|  | PatchTST | 0.304 | 0.551 | 0.861 | 0.985 | 0.130 |
|  | iTransformer | 0.285 | 0.564 | 0.949 | 1.100 | 0.136 |
|  | Mamba (real poles) | 0.327 | 0.618 | 1.113 | 1.315 | 0.317 |
|  | FAMamba (ours) | 0.350 | 0.679 | 1.209 | 1.377 | 0.382 |
| ETTm1 | DLinear | 0.303 | 0.825 | 1.026 | 1.065 | 0.105 |
|  | Autoformer | 0.442 | 1.064 | 1.053 | 1.028 | 0.044 |
|  | PatchTST | 0.283 | 0.800 | 1.001 | 1.028 | 0.079 |
|  | iTransformer | 0.297 | 0.878 | 1.036 | 1.075 | 0.118 |
|  | Mamba (real poles) | 0.321 | 0.931 | 1.105 | 1.166 | 0.200 |
|  | FAMamba (ours) | 0.317 | 1.095 | 1.323 | 1.326 | 0.381 |
| Weather | DLinear | 0.335 | 0.996 | 1.033 | 1.064 | 0.085 |
|  | Autoformer | 0.365 | 1.011 | 1.003 | 1.002 | 0.003 |
|  | PatchTST | 0.308 | 0.983 | 1.002 | 1.015 | 0.037 |
|  | iTransformer | 0.320 | 0.986 | 1.007 | 1.023 | 0.043 |
|  | Mamba (real poles) | 0.335 | 0.997 | 1.016 | 1.032 | 0.046 |
|  | FAMamba (ours) | 0.332 | 1.004 | 1.022 | 1.029 | 0.045 |
| Electricity | DLinear | 0.204 | 0.254 | 0.526 | 0.919 | 0.152 |
|  | Autoformer | 0.340 | 0.600 | 0.854 | 1.012 | 0.063 |
|  | PatchTST | 0.176 | 0.237 | 0.463 | 0.706 | 0.282 |
|  | iTransformer | 0.168 | 0.244 | 0.491 | 0.851 | 0.103 |
|  | Mamba (real poles) | 0.189 | 0.319 | 0.748 | 1.019 | 0.030 |
|  | FAMamba (ours) | 0.197 | 0.309 | 0.698 | 1.061 | 0.139 |
