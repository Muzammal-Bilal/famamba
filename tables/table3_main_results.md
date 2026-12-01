**Table 3. Multivariate forecasting error on the four benchmarks. Lookback 96; lower is better.**

| Dataset | Horizon | Metric | DLinear | iTransformer | Mamba (real poles) | FAMamba (ours) |
| --- | --- | --- | --- | --- | --- | --- |
| ETTh1 | 96 | MAE | 0.395 | 0.405 | 0.447 | 0.448 |
| ETTh1 | 96 | MSE | 0.387 | 0.393 | 0.433 | 0.436 |
| ETTh1 | 192 | MAE | 0.425 | 0.435 | 0.512 | 0.484 |
| ETTh1 | 192 | MSE | 0.438 | 0.446 | 0.570 | 0.502 |
| ETTh1 | 336 | MAE | 0.446 | 0.454 | 0.478 | 0.496 |
| ETTh1 | 336 | MSE | 0.480 | 0.490 | 0.510 | 0.536 |
| ETTh1 | 720 | MAE | 0.469 | 0.481 | 0.534 | 0.535 |
| ETTh1 | 720 | MSE | 0.480 | 0.499 | 0.580 | 0.587 |
| ETTm1 | 96 | MAE | 0.368 | 0.381 | 0.396 | 0.402 |
| ETTm1 | 96 | MSE | 0.350 | 0.358 | 0.368 | 0.376 |
| ETTm1 | 192 | MAE | 0.387 | 0.389 | 0.415 | 0.410 |
| ETTm1 | 192 | MSE | 0.388 | 0.376 | 0.416 | 0.395 |
| ETTm1 | 336 | MAE | 0.408 | 0.413 | 0.431 | 0.434 |
| ETTm1 | 336 | MSE | 0.421 | 0.413 | 0.429 | 0.436 |
| ETTm1 | 720 | MAE | 0.441 | 0.454 | 0.480 | 0.471 |
| ETTm1 | 720 | MSE | 0.481 | 0.493 | 0.522 | 0.493 |
| Weather | 96 | MAE | 0.233 | 0.221 | 0.233 | 0.231 |
| Weather | 96 | MSE | 0.193 | 0.177 | 0.181 | 0.180 |
| Weather | 192 | MAE | 0.269 | 0.261 | 0.285 | -- |
| Weather | 192 | MSE | 0.237 | 0.225 | 0.241 | -- |
| Weather | 336 | MAE | 0.304 | 0.300 | 0.317 | 0.309 |
| Weather | 336 | MSE | 0.288 | 0.279 | 0.293 | 0.285 |
| Weather | 720 | MAE | 0.350 | 0.348 | 0.353 | -- |
| Weather | 720 | MSE | 0.360 | 0.353 | 0.356 | -- |
| Electricity | 96 | MAE | 0.283 | 0.253 | 0.317 | 0.317 |
| Electricity | 96 | MSE | 0.203 | 0.157 | 0.210 | 0.213 |
| Electricity | 192 | MAE | 0.286 | -- | 0.316 | 0.327 |
| Electricity | 192 | MSE | 0.203 | -- | 0.212 | 0.227 |
| Electricity | 336 | MAE | 0.301 | -- | 0.333 | -- |
| Electricity | 336 | MSE | 0.218 | -- | 0.231 | -- |
| Electricity | 720 | MAE | 0.333 | -- | -- | -- |
| Electricity | 720 | MSE | 0.259 | -- | -- | -- |
