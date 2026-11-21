# Pattern extraction report

Generated: 2026-11-15 07:19:57

## 1. Totals

- Pattern types processed: **8**
- Images exported: **3816**
- OHLCV CSV files exported (one per image): **3816**

## 2. Per pattern

Numbering runs over the whole pattern folder (0001, 0002, ...); the **last number equals the total number of images** of that pattern.

| pattern | csv_files_processed | csv_files_with_error | images | csv_files_exported | confirmed | first_number | last_number | check |
|---|---|---|---|---|---|---|---|---|
| V-Top | 20 | 0 | 369 | 369 | 369 | 1 | 369 | OK |
| V-Bottom | 20 | 0 | 536 | 536 | 536 | 1 | 536 | OK |
| Double Top | 20 | 0 | 755 | 755 | 755 | 1 | 755 | OK |
| Double Bottom | 20 | 0 | 1037 | 1037 | 1037 | 1 | 1037 | OK |
| Triple Top | 20 | 0 | 228 | 228 | 228 | 1 | 228 | OK |
| Triple Bottom | 20 | 0 | 292 | 292 | 292 | 1 | 292 | OK |
| Head and Shoulders | 20 | 0 | 212 | 212 | 212 | 1 | 212 | OK |
| Inverse Head and Shoulders | 20 | 0 | 387 | 387 | 387 | 1 | 387 | OK |

Check: image count = CSV count = last image number for every pattern, no gaps in the numbering.

## 3. Images per timeframe and pattern

| timeframe | V-Top | V-Bottom | Double Top | Double Bottom | Triple Top | Triple Bottom | Head and Shoulders | Inverse Head and Shoulders | Total |
|---|---|---|---|---|---|---|---|---|---|
| 15M | 252 | 343 | 548 | 665 | 153 | 183 | 152 | 260 | 2556 |
| 1H | 87 | 127 | 149 | 259 | 49 | 76 | 33 | 73 | 853 |
| 4H | 25 | 56 | 43 | 96 | 23 | 26 | 21 | 52 | 342 |
| 1D | 5 | 10 | 15 | 17 | 3 | 7 | 6 | 2 | 65 |
| Total | 369 | 536 | 755 | 1037 | 228 | 292 | 212 | 387 | 3816 |

## 4. Images per symbol (asset) and timeframe, all patterns together

| asset | 15M | 1H | 4H | 1D | Total |
|---|---|---|---|---|---|
| DEUIDXEUR | 445 | 149 | 63 | 12 | 669 |
| GBRIDXGBP | 601 | 174 | 66 | 7 | 848 |
| USA30IDXUSD | 521 | 161 | 62 | 21 | 765 |
| USA500IDXUSD | 532 | 183 | 69 | 8 | 792 |
| USATECHIDXUSD | 457 | 186 | 82 | 17 | 742 |
| Total | 2556 | 853 | 342 | 65 | 3816 |

## 5. Detail per pattern, symbol and timeframe

### V-Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| DEUIDXEUR | 15M | 44 | 44 | 44 | 1 | 44 | ok |
| DEUIDXEUR | 1H | 14 | 14 | 14 | 45 | 58 | ok |
| DEUIDXEUR | 4H | 7 | 7 | 7 | 59 | 65 | ok |
| DEUIDXEUR | 1D | 0 | 0 | 0 |  |  | ok |
| GBRIDXGBP | 15M | 60 | 60 | 60 | 66 | 125 | ok |
| GBRIDXGBP | 1H | 25 | 25 | 25 | 127 | 151 | ok |
| GBRIDXGBP | 4H | 6 | 6 | 6 | 152 | 157 | ok |
| GBRIDXGBP | 1D | 1 | 1 | 1 | 126 | 126 | ok |
| USA30IDXUSD | 15M | 57 | 57 | 57 | 158 | 214 | ok |
| USA30IDXUSD | 1H | 16 | 16 | 16 | 217 | 232 | ok |
| USA30IDXUSD | 4H | 1 | 1 | 1 | 233 | 233 | ok |
| USA30IDXUSD | 1D | 2 | 2 | 2 | 215 | 216 | ok |
| USA500IDXUSD | 15M | 39 | 39 | 39 | 234 | 272 | ok |
| USA500IDXUSD | 1H | 16 | 16 | 16 | 274 | 289 | ok |
| USA500IDXUSD | 4H | 4 | 4 | 4 | 290 | 293 | ok |
| USA500IDXUSD | 1D | 1 | 1 | 1 | 273 | 273 | ok |
| USATECHIDXUSD | 15M | 52 | 52 | 52 | 294 | 345 | ok |
| USATECHIDXUSD | 1H | 16 | 16 | 16 | 347 | 362 | ok |
| USATECHIDXUSD | 4H | 7 | 7 | 7 | 363 | 369 | ok |
| USATECHIDXUSD | 1D | 1 | 1 | 1 | 346 | 346 | ok |

### V-Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| DEUIDXEUR | 15M | 53 | 53 | 53 | 1 | 53 | ok |
| DEUIDXEUR | 1H | 19 | 19 | 19 | 55 | 73 | ok |
| DEUIDXEUR | 4H | 8 | 8 | 8 | 74 | 81 | ok |
| DEUIDXEUR | 1D | 1 | 1 | 1 | 54 | 54 | ok |
| GBRIDXGBP | 15M | 68 | 68 | 68 | 82 | 149 | ok |
| GBRIDXGBP | 1H | 20 | 20 | 20 | 152 | 171 | ok |
| GBRIDXGBP | 4H | 8 | 8 | 8 | 172 | 179 | ok |
| GBRIDXGBP | 1D | 2 | 2 | 2 | 150 | 151 | ok |
| USA30IDXUSD | 15M | 75 | 75 | 75 | 180 | 254 | ok |
| USA30IDXUSD | 1H | 26 | 26 | 26 | 261 | 286 | ok |
| USA30IDXUSD | 4H | 10 | 10 | 10 | 287 | 296 | ok |
| USA30IDXUSD | 1D | 6 | 6 | 6 | 255 | 260 | ok |
| USA500IDXUSD | 15M | 66 | 66 | 66 | 297 | 362 | ok |
| USA500IDXUSD | 1H | 37 | 37 | 37 | 364 | 400 | ok |
| USA500IDXUSD | 4H | 14 | 14 | 14 | 401 | 414 | ok |
| USA500IDXUSD | 1D | 1 | 1 | 1 | 363 | 363 | ok |
| USATECHIDXUSD | 15M | 81 | 81 | 81 | 415 | 495 | ok |
| USATECHIDXUSD | 1H | 25 | 25 | 25 | 496 | 520 | ok |
| USATECHIDXUSD | 4H | 16 | 16 | 16 | 521 | 536 | ok |
| USATECHIDXUSD | 1D | 0 | 0 | 0 |  |  | ok |

### Double Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| DEUIDXEUR | 15M | 93 | 93 | 93 | 1 | 93 | ok |
| DEUIDXEUR | 1H | 23 | 23 | 23 | 97 | 119 | ok |
| DEUIDXEUR | 4H | 3 | 3 | 3 | 120 | 122 | ok |
| DEUIDXEUR | 1D | 3 | 3 | 3 | 94 | 96 | ok |
| GBRIDXGBP | 15M | 156 | 156 | 156 | 123 | 278 | ok |
| GBRIDXGBP | 1H | 31 | 31 | 31 | 281 | 311 | ok |
| GBRIDXGBP | 4H | 15 | 15 | 15 | 312 | 326 | ok |
| GBRIDXGBP | 1D | 2 | 2 | 2 | 279 | 280 | ok |
| USA30IDXUSD | 15M | 109 | 109 | 109 | 327 | 435 | ok |
| USA30IDXUSD | 1H | 25 | 25 | 25 | 441 | 465 | ok |
| USA30IDXUSD | 4H | 7 | 7 | 7 | 466 | 472 | ok |
| USA30IDXUSD | 1D | 5 | 5 | 5 | 436 | 440 | ok |
| USA500IDXUSD | 15M | 108 | 108 | 108 | 473 | 580 | ok |
| USA500IDXUSD | 1H | 30 | 30 | 30 | 584 | 613 | ok |
| USA500IDXUSD | 4H | 3 | 3 | 3 | 614 | 616 | ok |
| USA500IDXUSD | 1D | 3 | 3 | 3 | 581 | 583 | ok |
| USATECHIDXUSD | 15M | 82 | 82 | 82 | 617 | 698 | ok |
| USATECHIDXUSD | 1H | 40 | 40 | 40 | 701 | 740 | ok |
| USATECHIDXUSD | 4H | 15 | 15 | 15 | 741 | 755 | ok |
| USATECHIDXUSD | 1D | 2 | 2 | 2 | 699 | 700 | ok |

### Double Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| DEUIDXEUR | 15M | 109 | 109 | 109 | 1 | 109 | ok |
| DEUIDXEUR | 1H | 52 | 52 | 52 | 115 | 166 | ok |
| DEUIDXEUR | 4H | 22 | 22 | 22 | 167 | 188 | ok |
| DEUIDXEUR | 1D | 5 | 5 | 5 | 110 | 114 | ok |
| GBRIDXGBP | 15M | 138 | 138 | 138 | 189 | 326 | ok |
| GBRIDXGBP | 1H | 49 | 49 | 49 | 328 | 376 | ok |
| GBRIDXGBP | 4H | 15 | 15 | 15 | 377 | 391 | ok |
| GBRIDXGBP | 1D | 1 | 1 | 1 | 327 | 327 | ok |
| USA30IDXUSD | 15M | 140 | 140 | 140 | 392 | 531 | ok |
| USA30IDXUSD | 1H | 51 | 51 | 51 | 536 | 586 | ok |
| USA30IDXUSD | 4H | 17 | 17 | 17 | 587 | 603 | ok |
| USA30IDXUSD | 1D | 4 | 4 | 4 | 532 | 535 | ok |
| USA500IDXUSD | 15M | 152 | 152 | 152 | 604 | 755 | ok |
| USA500IDXUSD | 1H | 50 | 50 | 50 | 758 | 807 | ok |
| USA500IDXUSD | 4H | 21 | 21 | 21 | 808 | 828 | ok |
| USA500IDXUSD | 1D | 2 | 2 | 2 | 756 | 757 | ok |
| USATECHIDXUSD | 15M | 126 | 126 | 126 | 829 | 954 | ok |
| USATECHIDXUSD | 1H | 57 | 57 | 57 | 960 | 1016 | ok |
| USATECHIDXUSD | 4H | 21 | 21 | 21 | 1017 | 1037 | ok |
| USATECHIDXUSD | 1D | 5 | 5 | 5 | 955 | 959 | ok |

### Triple Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| DEUIDXEUR | 15M | 27 | 27 | 27 | 1 | 27 | ok |
| DEUIDXEUR | 1H | 9 | 9 | 9 | 28 | 36 | ok |
| DEUIDXEUR | 4H | 6 | 6 | 6 | 37 | 42 | ok |
| DEUIDXEUR | 1D | 0 | 0 | 0 |  |  | ok |
| GBRIDXGBP | 15M | 49 | 49 | 49 | 43 | 91 | ok |
| GBRIDXGBP | 1H | 10 | 10 | 10 | 93 | 102 | ok |
| GBRIDXGBP | 4H | 2 | 2 | 2 | 103 | 104 | ok |
| GBRIDXGBP | 1D | 1 | 1 | 1 | 92 | 92 | ok |
| USA30IDXUSD | 15M | 27 | 27 | 27 | 105 | 131 | ok |
| USA30IDXUSD | 1H | 10 | 10 | 10 | 132 | 141 | ok |
| USA30IDXUSD | 4H | 3 | 3 | 3 | 142 | 144 | ok |
| USA30IDXUSD | 1D | 0 | 0 | 0 |  |  | ok |
| USA500IDXUSD | 15M | 31 | 31 | 31 | 145 | 175 | ok |
| USA500IDXUSD | 1H | 6 | 6 | 6 | 176 | 181 | ok |
| USA500IDXUSD | 4H | 7 | 7 | 7 | 182 | 188 | ok |
| USA500IDXUSD | 1D | 0 | 0 | 0 |  |  | ok |
| USATECHIDXUSD | 15M | 19 | 19 | 19 | 189 | 207 | ok |
| USATECHIDXUSD | 1H | 14 | 14 | 14 | 210 | 223 | ok |
| USATECHIDXUSD | 4H | 5 | 5 | 5 | 224 | 228 | ok |
| USATECHIDXUSD | 1D | 2 | 2 | 2 | 208 | 209 | ok |

### Triple Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| DEUIDXEUR | 15M | 39 | 39 | 39 | 1 | 39 | ok |
| DEUIDXEUR | 1H | 18 | 18 | 18 | 41 | 58 | ok |
| DEUIDXEUR | 4H | 3 | 3 | 3 | 59 | 61 | ok |
| DEUIDXEUR | 1D | 1 | 1 | 1 | 40 | 40 | ok |
| GBRIDXGBP | 15M | 37 | 37 | 37 | 62 | 98 | ok |
| GBRIDXGBP | 1H | 14 | 14 | 14 | 99 | 112 | ok |
| GBRIDXGBP | 4H | 8 | 8 | 8 | 113 | 120 | ok |
| GBRIDXGBP | 1D | 0 | 0 | 0 |  |  | ok |
| USA30IDXUSD | 15M | 36 | 36 | 36 | 121 | 156 | ok |
| USA30IDXUSD | 1H | 14 | 14 | 14 | 160 | 173 | ok |
| USA30IDXUSD | 4H | 5 | 5 | 5 | 174 | 178 | ok |
| USA30IDXUSD | 1D | 3 | 3 | 3 | 157 | 159 | ok |
| USA500IDXUSD | 15M | 39 | 39 | 39 | 179 | 217 | ok |
| USA500IDXUSD | 1H | 17 | 17 | 17 | 218 | 234 | ok |
| USA500IDXUSD | 4H | 6 | 6 | 6 | 235 | 240 | ok |
| USA500IDXUSD | 1D | 0 | 0 | 0 |  |  | ok |
| USATECHIDXUSD | 15M | 32 | 32 | 32 | 241 | 272 | ok |
| USATECHIDXUSD | 1H | 13 | 13 | 13 | 276 | 288 | ok |
| USATECHIDXUSD | 4H | 4 | 4 | 4 | 289 | 292 | ok |
| USATECHIDXUSD | 1D | 3 | 3 | 3 | 273 | 275 | ok |

### Head and Shoulders

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| DEUIDXEUR | 15M | 31 | 31 | 31 | 1 | 31 | ok |
| DEUIDXEUR | 1H | 3 | 3 | 3 | 33 | 35 | ok |
| DEUIDXEUR | 4H | 3 | 3 | 3 | 36 | 38 | ok |
| DEUIDXEUR | 1D | 1 | 1 | 1 | 32 | 32 | ok |
| GBRIDXGBP | 15M | 40 | 40 | 40 | 39 | 78 | ok |
| GBRIDXGBP | 1H | 11 | 11 | 11 | 79 | 89 | ok |
| GBRIDXGBP | 4H | 1 | 1 | 1 | 90 | 90 | ok |
| GBRIDXGBP | 1D | 0 | 0 | 0 |  |  | ok |
| USA30IDXUSD | 15M | 23 | 23 | 23 | 91 | 113 | ok |
| USA30IDXUSD | 1H | 6 | 6 | 6 | 115 | 120 | ok |
| USA30IDXUSD | 4H | 7 | 7 | 7 | 121 | 127 | ok |
| USA30IDXUSD | 1D | 1 | 1 | 1 | 114 | 114 | ok |
| USA500IDXUSD | 15M | 37 | 37 | 37 | 128 | 164 | ok |
| USA500IDXUSD | 1H | 5 | 5 | 5 | 166 | 170 | ok |
| USA500IDXUSD | 4H | 3 | 3 | 3 | 171 | 173 | ok |
| USA500IDXUSD | 1D | 1 | 1 | 1 | 165 | 165 | ok |
| USATECHIDXUSD | 15M | 21 | 21 | 21 | 174 | 194 | ok |
| USATECHIDXUSD | 1H | 8 | 8 | 8 | 198 | 205 | ok |
| USATECHIDXUSD | 4H | 7 | 7 | 7 | 206 | 212 | ok |
| USATECHIDXUSD | 1D | 3 | 3 | 3 | 195 | 197 | ok |

### Inverse Head and Shoulders

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| DEUIDXEUR | 15M | 49 | 49 | 49 | 1 | 49 | ok |
| DEUIDXEUR | 1H | 11 | 11 | 11 | 51 | 61 | ok |
| DEUIDXEUR | 4H | 11 | 11 | 11 | 62 | 72 | ok |
| DEUIDXEUR | 1D | 1 | 1 | 1 | 50 | 50 | ok |
| GBRIDXGBP | 15M | 53 | 53 | 53 | 73 | 125 | ok |
| GBRIDXGBP | 1H | 14 | 14 | 14 | 126 | 139 | ok |
| GBRIDXGBP | 4H | 11 | 11 | 11 | 140 | 150 | ok |
| GBRIDXGBP | 1D | 0 | 0 | 0 |  |  | ok |
| USA30IDXUSD | 15M | 54 | 54 | 54 | 151 | 204 | ok |
| USA30IDXUSD | 1H | 13 | 13 | 13 | 205 | 217 | ok |
| USA30IDXUSD | 4H | 12 | 12 | 12 | 218 | 229 | ok |
| USA30IDXUSD | 1D | 0 | 0 | 0 |  |  | ok |
| USA500IDXUSD | 15M | 60 | 60 | 60 | 230 | 289 | ok |
| USA500IDXUSD | 1H | 22 | 22 | 22 | 290 | 311 | ok |
| USA500IDXUSD | 4H | 11 | 11 | 11 | 312 | 322 | ok |
| USA500IDXUSD | 1D | 0 | 0 | 0 |  |  | ok |
| USATECHIDXUSD | 15M | 44 | 44 | 44 | 323 | 366 | ok |
| USATECHIDXUSD | 1H | 13 | 13 | 13 | 368 | 380 | ok |
| USATECHIDXUSD | 4H | 7 | 7 | 7 | 381 | 387 | ok |
| USATECHIDXUSD | 1D | 1 | 1 | 1 | 367 | 367 | ok |

