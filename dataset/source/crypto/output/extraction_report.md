# Pattern extraction report

Generated: 2026-10-21 12:24:46

## 1. Totals

- Pattern types processed: **8**
- Images exported: **5596**
- OHLCV CSV files exported (one per image): **5596**

## 2. Per pattern

Numbering runs over the whole pattern folder (0001, 0002, ...); the **last number equals the total number of images** of that pattern.

| pattern | csv_files_processed | csv_files_with_error | images | csv_files_exported | confirmed | first_number | last_number | check |
|---|---|---|---|---|---|---|---|---|
| V-Top | 36 | 0 | 544 | 544 | 544 | 1 | 544 | OK |
| V-Bottom | 36 | 0 | 658 | 658 | 658 | 1 | 658 | OK |
| Double Top | 36 | 0 | 1167 | 1167 | 1167 | 1 | 1167 | OK |
| Double Bottom | 36 | 0 | 1370 | 1370 | 1370 | 1 | 1370 | OK |
| Triple Top | 36 | 0 | 385 | 385 | 385 | 1 | 385 | OK |
| Triple Bottom | 36 | 0 | 415 | 415 | 415 | 1 | 415 | OK |
| Head and Shoulders | 36 | 0 | 465 | 465 | 465 | 1 | 465 | OK |
| Inverse Head and Shoulders | 36 | 0 | 592 | 592 | 592 | 1 | 592 | OK |

Check: image count = CSV count = last image number for every pattern, no gaps in the numbering.

## 3. Images per timeframe and pattern

| timeframe | V-Top | V-Bottom | Double Top | Double Bottom | Triple Top | Triple Bottom | Head and Shoulders | Inverse Head and Shoulders | Total |
|---|---|---|---|---|---|---|---|---|---|
| 15M | 449 | 515 | 940 | 1043 | 330 | 327 | 388 | 483 | 4475 |
| 1H | 69 | 106 | 181 | 258 | 42 | 64 | 67 | 80 | 867 |
| 4H | 24 | 36 | 39 | 60 | 12 | 21 | 8 | 26 | 226 |
| 1D | 2 | 1 | 7 | 9 | 1 | 3 | 2 | 3 | 28 |
| Total | 544 | 658 | 1167 | 1370 | 385 | 415 | 465 | 592 | 5596 |

## 4. Images per symbol (asset) and timeframe, all patterns together

| asset | 15M | 1H | 4H | 1D | Total |
|---|---|---|---|---|---|
| ADAUSDT | 466 | 106 | 27 | 4 | 603 |
| BTCUSD | 443 | 69 | 28 | 4 | 544 |
| DOGEUSDT | 320 | 66 | 11 | 2 | 399 |
| ETCUSDT | 667 | 128 | 33 | 2 | 830 |
| ETHUSD | 415 | 72 | 25 | 8 | 520 |
| LINKUSDT | 672 | 146 | 30 | 1 | 849 |
| LTCUSDT | 696 | 130 | 40 | 3 | 869 |
| SOLUSDT | 467 | 63 | 17 | 0 | 547 |
| XRPUSDT | 329 | 87 | 15 | 4 | 435 |
| Total | 4475 | 867 | 226 | 28 | 5596 |

## 5. Detail per pattern, symbol and timeframe

### V-Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| ADAUSDT | 15M | 64 | 64 | 64 | 1 | 64 | ok |
| ADAUSDT | 1H | 8 | 8 | 8 | 66 | 73 | ok |
| ADAUSDT | 4H | 3 | 3 | 3 | 74 | 76 | ok |
| ADAUSDT | 1D | 1 | 1 | 1 | 65 | 65 | ok |
| BTCUSD | 15M | 42 | 42 | 42 | 77 | 118 | ok |
| BTCUSD | 1H | 4 | 4 | 4 | 119 | 122 | ok |
| BTCUSD | 4H | 3 | 3 | 3 | 123 | 125 | ok |
| BTCUSD | 1D | 0 | 0 | 0 |  |  | ok |
| DOGEUSDT | 15M | 39 | 39 | 39 | 126 | 164 | ok |
| DOGEUSDT | 1H | 9 | 9 | 9 | 165 | 173 | ok |
| DOGEUSDT | 4H | 1 | 1 | 1 | 174 | 174 | ok |
| DOGEUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| ETCUSDT | 15M | 67 | 67 | 67 | 175 | 241 | ok |
| ETCUSDT | 1H | 8 | 8 | 8 | 242 | 249 | ok |
| ETCUSDT | 4H | 3 | 3 | 3 | 250 | 252 | ok |
| ETCUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| ETHUSD | 15M | 52 | 52 | 52 | 253 | 304 | ok |
| ETHUSD | 1H | 4 | 4 | 4 | 305 | 308 | ok |
| ETHUSD | 4H | 3 | 3 | 3 | 309 | 311 | ok |
| ETHUSD | 1D | 0 | 0 | 0 |  |  | ok |
| LINKUSDT | 15M | 59 | 59 | 59 | 312 | 370 | ok |
| LINKUSDT | 1H | 11 | 11 | 11 | 371 | 381 | ok |
| LINKUSDT | 4H | 4 | 4 | 4 | 382 | 385 | ok |
| LINKUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| LTCUSDT | 15M | 48 | 48 | 48 | 386 | 433 | ok |
| LTCUSDT | 1H | 15 | 15 | 15 | 434 | 448 | ok |
| LTCUSDT | 4H | 2 | 2 | 2 | 449 | 450 | ok |
| LTCUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| SOLUSDT | 15M | 45 | 45 | 45 | 451 | 495 | ok |
| SOLUSDT | 1H | 4 | 4 | 4 | 496 | 499 | ok |
| SOLUSDT | 4H | 3 | 3 | 3 | 500 | 502 | ok |
| SOLUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| XRPUSDT | 15M | 33 | 33 | 33 | 503 | 535 | ok |
| XRPUSDT | 1H | 6 | 6 | 6 | 537 | 542 | ok |
| XRPUSDT | 4H | 2 | 2 | 2 | 543 | 544 | ok |
| XRPUSDT | 1D | 1 | 1 | 1 | 536 | 536 | ok |

### V-Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| ADAUSDT | 15M | 74 | 74 | 74 | 1 | 74 | ok |
| ADAUSDT | 1H | 20 | 20 | 20 | 75 | 94 | ok |
| ADAUSDT | 4H | 4 | 4 | 4 | 95 | 98 | ok |
| ADAUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| BTCUSD | 15M | 51 | 51 | 51 | 99 | 149 | ok |
| BTCUSD | 1H | 10 | 10 | 10 | 150 | 159 | ok |
| BTCUSD | 4H | 7 | 7 | 7 | 160 | 166 | ok |
| BTCUSD | 1D | 0 | 0 | 0 |  |  | ok |
| DOGEUSDT | 15M | 44 | 44 | 44 | 167 | 210 | ok |
| DOGEUSDT | 1H | 8 | 8 | 8 | 211 | 218 | ok |
| DOGEUSDT | 4H | 2 | 2 | 2 | 219 | 220 | ok |
| DOGEUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| ETCUSDT | 15M | 73 | 73 | 73 | 221 | 293 | ok |
| ETCUSDT | 1H | 14 | 14 | 14 | 294 | 307 | ok |
| ETCUSDT | 4H | 7 | 7 | 7 | 308 | 314 | ok |
| ETCUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| ETHUSD | 15M | 43 | 43 | 43 | 315 | 357 | ok |
| ETHUSD | 1H | 12 | 12 | 12 | 358 | 369 | ok |
| ETHUSD | 4H | 4 | 4 | 4 | 370 | 373 | ok |
| ETHUSD | 1D | 0 | 0 | 0 |  |  | ok |
| LINKUSDT | 15M | 76 | 76 | 76 | 374 | 449 | ok |
| LINKUSDT | 1H | 15 | 15 | 15 | 450 | 464 | ok |
| LINKUSDT | 4H | 6 | 6 | 6 | 465 | 470 | ok |
| LINKUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| LTCUSDT | 15M | 76 | 76 | 76 | 471 | 546 | ok |
| LTCUSDT | 1H | 9 | 9 | 9 | 548 | 556 | ok |
| LTCUSDT | 4H | 5 | 5 | 5 | 557 | 561 | ok |
| LTCUSDT | 1D | 1 | 1 | 1 | 547 | 547 | ok |
| SOLUSDT | 15M | 51 | 51 | 51 | 562 | 612 | ok |
| SOLUSDT | 1H | 11 | 11 | 11 | 613 | 623 | ok |
| SOLUSDT | 4H | 0 | 0 | 0 |  |  | ok |
| SOLUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| XRPUSDT | 15M | 27 | 27 | 27 | 624 | 650 | ok |
| XRPUSDT | 1H | 7 | 7 | 7 | 651 | 657 | ok |
| XRPUSDT | 4H | 1 | 1 | 1 | 658 | 658 | ok |
| XRPUSDT | 1D | 0 | 0 | 0 |  |  | ok |

### Double Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| ADAUSDT | 15M | 94 | 94 | 94 | 1 | 94 | ok |
| ADAUSDT | 1H | 22 | 22 | 22 | 95 | 116 | ok |
| ADAUSDT | 4H | 4 | 4 | 4 | 117 | 120 | ok |
| ADAUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| BTCUSD | 15M | 107 | 107 | 107 | 121 | 227 | ok |
| BTCUSD | 1H | 13 | 13 | 13 | 231 | 243 | ok |
| BTCUSD | 4H | 4 | 4 | 4 | 244 | 247 | ok |
| BTCUSD | 1D | 3 | 3 | 3 | 228 | 230 | ok |
| DOGEUSDT | 15M | 64 | 64 | 64 | 248 | 311 | ok |
| DOGEUSDT | 1H | 7 | 7 | 7 | 313 | 319 | ok |
| DOGEUSDT | 4H | 2 | 2 | 2 | 320 | 321 | ok |
| DOGEUSDT | 1D | 1 | 1 | 1 | 312 | 312 | ok |
| ETCUSDT | 15M | 153 | 153 | 153 | 322 | 474 | ok |
| ETCUSDT | 1H | 33 | 33 | 33 | 475 | 507 | ok |
| ETCUSDT | 4H | 5 | 5 | 5 | 508 | 512 | ok |
| ETCUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| ETHUSD | 15M | 67 | 67 | 67 | 513 | 579 | ok |
| ETHUSD | 1H | 17 | 17 | 17 | 581 | 597 | ok |
| ETHUSD | 4H | 3 | 3 | 3 | 598 | 600 | ok |
| ETHUSD | 1D | 1 | 1 | 1 | 580 | 580 | ok |
| LINKUSDT | 15M | 139 | 139 | 139 | 601 | 739 | ok |
| LINKUSDT | 1H | 37 | 37 | 37 | 741 | 777 | ok |
| LINKUSDT | 4H | 5 | 5 | 5 | 778 | 782 | ok |
| LINKUSDT | 1D | 1 | 1 | 1 | 740 | 740 | ok |
| LTCUSDT | 15M | 149 | 149 | 149 | 783 | 931 | ok |
| LTCUSDT | 1H | 27 | 27 | 27 | 932 | 958 | ok |
| LTCUSDT | 4H | 11 | 11 | 11 | 959 | 969 | ok |
| LTCUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| SOLUSDT | 15M | 93 | 93 | 93 | 970 | 1062 | ok |
| SOLUSDT | 1H | 9 | 9 | 9 | 1063 | 1071 | ok |
| SOLUSDT | 4H | 2 | 2 | 2 | 1072 | 1073 | ok |
| SOLUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| XRPUSDT | 15M | 74 | 74 | 74 | 1074 | 1147 | ok |
| XRPUSDT | 1H | 16 | 16 | 16 | 1149 | 1164 | ok |
| XRPUSDT | 4H | 3 | 3 | 3 | 1165 | 1167 | ok |
| XRPUSDT | 1D | 1 | 1 | 1 | 1148 | 1148 | ok |

### Double Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| ADAUSDT | 15M | 95 | 95 | 95 | 1 | 95 | ok |
| ADAUSDT | 1H | 32 | 32 | 32 | 99 | 130 | ok |
| ADAUSDT | 4H | 7 | 7 | 7 | 131 | 137 | ok |
| ADAUSDT | 1D | 3 | 3 | 3 | 96 | 98 | ok |
| BTCUSD | 15M | 120 | 120 | 120 | 138 | 257 | ok |
| BTCUSD | 1H | 20 | 20 | 20 | 258 | 277 | ok |
| BTCUSD | 4H | 6 | 6 | 6 | 278 | 283 | ok |
| BTCUSD | 1D | 0 | 0 | 0 |  |  | ok |
| DOGEUSDT | 15M | 67 | 67 | 67 | 284 | 350 | ok |
| DOGEUSDT | 1H | 25 | 25 | 25 | 352 | 376 | ok |
| DOGEUSDT | 4H | 3 | 3 | 3 | 377 | 379 | ok |
| DOGEUSDT | 1D | 1 | 1 | 1 | 351 | 351 | ok |
| ETCUSDT | 15M | 134 | 134 | 134 | 380 | 513 | ok |
| ETCUSDT | 1H | 31 | 31 | 31 | 515 | 545 | ok |
| ETCUSDT | 4H | 10 | 10 | 10 | 546 | 555 | ok |
| ETCUSDT | 1D | 1 | 1 | 1 | 514 | 514 | ok |
| ETHUSD | 15M | 118 | 118 | 118 | 556 | 673 | ok |
| ETHUSD | 1H | 19 | 19 | 19 | 677 | 695 | ok |
| ETHUSD | 4H | 5 | 5 | 5 | 696 | 700 | ok |
| ETHUSD | 1D | 3 | 3 | 3 | 674 | 676 | ok |
| LINKUSDT | 15M | 147 | 147 | 147 | 701 | 847 | ok |
| LINKUSDT | 1H | 39 | 39 | 39 | 848 | 886 | ok |
| LINKUSDT | 4H | 8 | 8 | 8 | 887 | 894 | ok |
| LINKUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| LTCUSDT | 15M | 173 | 173 | 173 | 895 | 1067 | ok |
| LTCUSDT | 1H | 42 | 42 | 42 | 1068 | 1109 | ok |
| LTCUSDT | 4H | 11 | 11 | 11 | 1110 | 1120 | ok |
| LTCUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| SOLUSDT | 15M | 103 | 103 | 103 | 1121 | 1223 | ok |
| SOLUSDT | 1H | 25 | 25 | 25 | 1224 | 1248 | ok |
| SOLUSDT | 4H | 6 | 6 | 6 | 1249 | 1254 | ok |
| SOLUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| XRPUSDT | 15M | 86 | 86 | 86 | 1255 | 1340 | ok |
| XRPUSDT | 1H | 25 | 25 | 25 | 1342 | 1366 | ok |
| XRPUSDT | 4H | 4 | 4 | 4 | 1367 | 1370 | ok |
| XRPUSDT | 1D | 1 | 1 | 1 | 1341 | 1341 | ok |

### Triple Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| ADAUSDT | 15M | 31 | 31 | 31 | 1 | 31 | ok |
| ADAUSDT | 1H | 3 | 3 | 3 | 32 | 34 | ok |
| ADAUSDT | 4H | 2 | 2 | 2 | 35 | 36 | ok |
| ADAUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| BTCUSD | 15M | 27 | 27 | 27 | 37 | 63 | ok |
| BTCUSD | 1H | 1 | 1 | 1 | 64 | 64 | ok |
| BTCUSD | 4H | 0 | 0 | 0 |  |  | ok |
| BTCUSD | 1D | 0 | 0 | 0 |  |  | ok |
| DOGEUSDT | 15M | 20 | 20 | 20 | 65 | 84 | ok |
| DOGEUSDT | 1H | 2 | 2 | 2 | 85 | 86 | ok |
| DOGEUSDT | 4H | 0 | 0 | 0 |  |  | ok |
| DOGEUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| ETCUSDT | 15M | 45 | 45 | 45 | 87 | 131 | ok |
| ETCUSDT | 1H | 6 | 6 | 6 | 132 | 137 | ok |
| ETCUSDT | 4H | 1 | 1 | 1 | 138 | 138 | ok |
| ETCUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| ETHUSD | 15M | 21 | 21 | 21 | 139 | 159 | ok |
| ETHUSD | 1H | 3 | 3 | 3 | 160 | 162 | ok |
| ETHUSD | 4H | 2 | 2 | 2 | 163 | 164 | ok |
| ETHUSD | 1D | 0 | 0 | 0 |  |  | ok |
| LINKUSDT | 15M | 64 | 64 | 64 | 165 | 228 | ok |
| LINKUSDT | 1H | 10 | 10 | 10 | 229 | 238 | ok |
| LINKUSDT | 4H | 3 | 3 | 3 | 239 | 241 | ok |
| LINKUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| LTCUSDT | 15M | 54 | 54 | 54 | 242 | 295 | ok |
| LTCUSDT | 1H | 9 | 9 | 9 | 296 | 304 | ok |
| LTCUSDT | 4H | 2 | 2 | 2 | 305 | 306 | ok |
| LTCUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| SOLUSDT | 15M | 45 | 45 | 45 | 307 | 351 | ok |
| SOLUSDT | 1H | 3 | 3 | 3 | 352 | 354 | ok |
| SOLUSDT | 4H | 1 | 1 | 1 | 355 | 355 | ok |
| SOLUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| XRPUSDT | 15M | 23 | 23 | 23 | 356 | 378 | ok |
| XRPUSDT | 1H | 5 | 5 | 5 | 380 | 384 | ok |
| XRPUSDT | 4H | 1 | 1 | 1 | 385 | 385 | ok |
| XRPUSDT | 1D | 1 | 1 | 1 | 379 | 379 | ok |

### Triple Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| ADAUSDT | 15M | 29 | 29 | 29 | 1 | 29 | ok |
| ADAUSDT | 1H | 6 | 6 | 6 | 30 | 35 | ok |
| ADAUSDT | 4H | 1 | 1 | 1 | 36 | 36 | ok |
| ADAUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| BTCUSD | 15M | 25 | 25 | 25 | 37 | 61 | ok |
| BTCUSD | 1H | 6 | 6 | 6 | 62 | 67 | ok |
| BTCUSD | 4H | 4 | 4 | 4 | 68 | 71 | ok |
| BTCUSD | 1D | 0 | 0 | 0 |  |  | ok |
| DOGEUSDT | 15M | 19 | 19 | 19 | 72 | 90 | ok |
| DOGEUSDT | 1H | 1 | 1 | 1 | 91 | 91 | ok |
| DOGEUSDT | 4H | 0 | 0 | 0 |  |  | ok |
| DOGEUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| ETCUSDT | 15M | 65 | 65 | 65 | 92 | 156 | ok |
| ETCUSDT | 1H | 7 | 7 | 7 | 158 | 164 | ok |
| ETCUSDT | 4H | 2 | 2 | 2 | 165 | 166 | ok |
| ETCUSDT | 1D | 1 | 1 | 1 | 157 | 157 | ok |
| ETHUSD | 15M | 38 | 38 | 38 | 167 | 204 | ok |
| ETHUSD | 1H | 7 | 7 | 7 | 207 | 213 | ok |
| ETHUSD | 4H | 3 | 3 | 3 | 214 | 216 | ok |
| ETHUSD | 1D | 2 | 2 | 2 | 205 | 206 | ok |
| LINKUSDT | 15M | 49 | 49 | 49 | 217 | 265 | ok |
| LINKUSDT | 1H | 16 | 16 | 16 | 266 | 281 | ok |
| LINKUSDT | 4H | 2 | 2 | 2 | 282 | 283 | ok |
| LINKUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| LTCUSDT | 15M | 50 | 50 | 50 | 284 | 333 | ok |
| LTCUSDT | 1H | 10 | 10 | 10 | 334 | 343 | ok |
| LTCUSDT | 4H | 4 | 4 | 4 | 344 | 347 | ok |
| LTCUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| SOLUSDT | 15M | 31 | 31 | 31 | 348 | 378 | ok |
| SOLUSDT | 1H | 4 | 4 | 4 | 379 | 382 | ok |
| SOLUSDT | 4H | 2 | 2 | 2 | 383 | 384 | ok |
| SOLUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| XRPUSDT | 15M | 21 | 21 | 21 | 385 | 405 | ok |
| XRPUSDT | 1H | 7 | 7 | 7 | 406 | 412 | ok |
| XRPUSDT | 4H | 3 | 3 | 3 | 413 | 415 | ok |
| XRPUSDT | 1D | 0 | 0 | 0 |  |  | ok |

### Head and Shoulders

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| ADAUSDT | 15M | 38 | 38 | 38 | 1 | 38 | ok |
| ADAUSDT | 1H | 8 | 8 | 8 | 39 | 46 | ok |
| ADAUSDT | 4H | 1 | 1 | 1 | 47 | 47 | ok |
| ADAUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| BTCUSD | 15M | 23 | 23 | 23 | 48 | 70 | ok |
| BTCUSD | 1H | 3 | 3 | 3 | 71 | 73 | ok |
| BTCUSD | 4H | 1 | 1 | 1 | 74 | 74 | ok |
| BTCUSD | 1D | 0 | 0 | 0 |  |  | ok |
| DOGEUSDT | 15M | 27 | 27 | 27 | 75 | 101 | ok |
| DOGEUSDT | 1H | 9 | 9 | 9 | 102 | 110 | ok |
| DOGEUSDT | 4H | 1 | 1 | 1 | 111 | 111 | ok |
| DOGEUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| ETCUSDT | 15M | 62 | 62 | 62 | 112 | 173 | ok |
| ETCUSDT | 1H | 14 | 14 | 14 | 174 | 187 | ok |
| ETCUSDT | 4H | 1 | 1 | 1 | 188 | 188 | ok |
| ETCUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| ETHUSD | 15M | 29 | 29 | 29 | 189 | 217 | ok |
| ETHUSD | 1H | 2 | 2 | 2 | 219 | 220 | ok |
| ETHUSD | 4H | 1 | 1 | 1 | 221 | 221 | ok |
| ETHUSD | 1D | 1 | 1 | 1 | 218 | 218 | ok |
| LINKUSDT | 15M | 68 | 68 | 68 | 222 | 289 | ok |
| LINKUSDT | 1H | 8 | 8 | 8 | 290 | 297 | ok |
| LINKUSDT | 4H | 0 | 0 | 0 |  |  | ok |
| LINKUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| LTCUSDT | 15M | 72 | 72 | 72 | 298 | 369 | ok |
| LTCUSDT | 1H | 8 | 8 | 8 | 371 | 378 | ok |
| LTCUSDT | 4H | 2 | 2 | 2 | 379 | 380 | ok |
| LTCUSDT | 1D | 1 | 1 | 1 | 370 | 370 | ok |
| SOLUSDT | 15M | 38 | 38 | 38 | 381 | 418 | ok |
| SOLUSDT | 1H | 4 | 4 | 4 | 419 | 422 | ok |
| SOLUSDT | 4H | 1 | 1 | 1 | 423 | 423 | ok |
| SOLUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| XRPUSDT | 15M | 31 | 31 | 31 | 424 | 454 | ok |
| XRPUSDT | 1H | 11 | 11 | 11 | 455 | 465 | ok |
| XRPUSDT | 4H | 0 | 0 | 0 |  |  | ok |
| XRPUSDT | 1D | 0 | 0 | 0 |  |  | ok |

### Inverse Head and Shoulders

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| ADAUSDT | 15M | 41 | 41 | 41 | 1 | 41 | ok |
| ADAUSDT | 1H | 7 | 7 | 7 | 42 | 48 | ok |
| ADAUSDT | 4H | 5 | 5 | 5 | 49 | 53 | ok |
| ADAUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| BTCUSD | 15M | 48 | 48 | 48 | 54 | 101 | ok |
| BTCUSD | 1H | 12 | 12 | 12 | 103 | 114 | ok |
| BTCUSD | 4H | 3 | 3 | 3 | 115 | 117 | ok |
| BTCUSD | 1D | 1 | 1 | 1 | 102 | 102 | ok |
| DOGEUSDT | 15M | 40 | 40 | 40 | 118 | 157 | ok |
| DOGEUSDT | 1H | 5 | 5 | 5 | 158 | 162 | ok |
| DOGEUSDT | 4H | 2 | 2 | 2 | 163 | 164 | ok |
| DOGEUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| ETCUSDT | 15M | 68 | 68 | 68 | 165 | 232 | ok |
| ETCUSDT | 1H | 15 | 15 | 15 | 233 | 247 | ok |
| ETCUSDT | 4H | 4 | 4 | 4 | 248 | 251 | ok |
| ETCUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| ETHUSD | 15M | 47 | 47 | 47 | 252 | 298 | ok |
| ETHUSD | 1H | 8 | 8 | 8 | 300 | 307 | ok |
| ETHUSD | 4H | 4 | 4 | 4 | 308 | 311 | ok |
| ETHUSD | 1D | 1 | 1 | 1 | 299 | 299 | ok |
| LINKUSDT | 15M | 70 | 70 | 70 | 312 | 381 | ok |
| LINKUSDT | 1H | 10 | 10 | 10 | 382 | 391 | ok |
| LINKUSDT | 4H | 2 | 2 | 2 | 392 | 393 | ok |
| LINKUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| LTCUSDT | 15M | 74 | 74 | 74 | 394 | 467 | ok |
| LTCUSDT | 1H | 10 | 10 | 10 | 469 | 478 | ok |
| LTCUSDT | 4H | 3 | 3 | 3 | 479 | 481 | ok |
| LTCUSDT | 1D | 1 | 1 | 1 | 468 | 468 | ok |
| SOLUSDT | 15M | 61 | 61 | 61 | 482 | 542 | ok |
| SOLUSDT | 1H | 3 | 3 | 3 | 543 | 545 | ok |
| SOLUSDT | 4H | 2 | 2 | 2 | 546 | 547 | ok |
| SOLUSDT | 1D | 0 | 0 | 0 |  |  | ok |
| XRPUSDT | 15M | 34 | 34 | 34 | 548 | 581 | ok |
| XRPUSDT | 1H | 10 | 10 | 10 | 582 | 591 | ok |
| XRPUSDT | 4H | 1 | 1 | 1 | 592 | 592 | ok |
| XRPUSDT | 1D | 0 | 0 | 0 |  |  | ok |

