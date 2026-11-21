# Pattern extraction report

Generated: 2026-11-15 07:02:49

## 1. Totals

- Pattern types processed: **8**
- Images exported: **1975**
- OHLCV CSV files exported (one per image): **1975**

## 2. Per pattern

Numbering runs over the whole pattern folder (0001, 0002, ...); the **last number equals the total number of images** of that pattern.

| pattern | csv_files_processed | csv_files_with_error | images | csv_files_exported | confirmed | first_number | last_number | check |
|---|---|---|---|---|---|---|---|---|
| V-Top | 12 | 0 | 213 | 213 | 213 | 1 | 213 | OK |
| V-Bottom | 12 | 0 | 255 | 255 | 255 | 1 | 255 | OK |
| Double Top | 12 | 0 | 450 | 450 | 450 | 1 | 450 | OK |
| Double Bottom | 12 | 0 | 494 | 494 | 494 | 1 | 494 | OK |
| Triple Top | 12 | 0 | 132 | 132 | 132 | 1 | 132 | OK |
| Triple Bottom | 12 | 0 | 133 | 133 | 133 | 1 | 133 | OK |
| Head and Shoulders | 12 | 0 | 148 | 148 | 148 | 1 | 148 | OK |
| Inverse Head and Shoulders | 12 | 0 | 150 | 150 | 150 | 1 | 150 | OK |

Check: image count = CSV count = last image number for every pattern, no gaps in the numbering.

## 3. Images per timeframe and pattern

| timeframe | V-Top | V-Bottom | Double Top | Double Bottom | Triple Top | Triple Bottom | Head and Shoulders | Inverse Head and Shoulders | Total |
|---|---|---|---|---|---|---|---|---|---|
| 15M | 148 | 169 | 305 | 317 | 82 | 83 | 104 | 92 | 1300 |
| 1H | 45 | 58 | 100 | 135 | 32 | 42 | 29 | 42 | 483 |
| 4H | 14 | 21 | 40 | 35 | 15 | 6 | 11 | 14 | 156 |
| 1D | 6 | 7 | 5 | 7 | 3 | 2 | 4 | 2 | 36 |
| Total | 213 | 255 | 450 | 494 | 132 | 133 | 148 | 150 | 1975 |

## 4. Images per symbol (asset) and timeframe, all patterns together

| asset | 15M | 1H | 4H | 1D | Total |
|---|---|---|---|---|---|
| BRENTCMDUSD | 536 | 166 | 52 | 13 | 767 |
| XAGUSD | 361 | 128 | 41 | 7 | 537 |
| XAUUSD | 403 | 189 | 63 | 16 | 671 |
| Total | 1300 | 483 | 156 | 36 | 1975 |

## 5. Detail per pattern, symbol and timeframe

### V-Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| BRENTCMDUSD | 15M | 61 | 61 | 61 | 1 | 61 | ok |
| BRENTCMDUSD | 1H | 17 | 17 | 17 | 64 | 80 | ok |
| BRENTCMDUSD | 4H | 2 | 2 | 2 | 81 | 82 | ok |
| BRENTCMDUSD | 1D | 2 | 2 | 2 | 62 | 63 | ok |
| XAGUSD | 15M | 42 | 42 | 42 | 83 | 124 | ok |
| XAGUSD | 1H | 11 | 11 | 11 | 126 | 136 | ok |
| XAGUSD | 4H | 2 | 2 | 2 | 137 | 138 | ok |
| XAGUSD | 1D | 1 | 1 | 1 | 125 | 125 | ok |
| XAUUSD | 15M | 45 | 45 | 45 | 139 | 183 | ok |
| XAUUSD | 1H | 17 | 17 | 17 | 187 | 203 | ok |
| XAUUSD | 4H | 10 | 10 | 10 | 204 | 213 | ok |
| XAUUSD | 1D | 3 | 3 | 3 | 184 | 186 | ok |

### V-Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| BRENTCMDUSD | 15M | 78 | 78 | 78 | 1 | 78 | ok |
| BRENTCMDUSD | 1H | 18 | 18 | 18 | 82 | 99 | ok |
| BRENTCMDUSD | 4H | 10 | 10 | 10 | 100 | 109 | ok |
| BRENTCMDUSD | 1D | 3 | 3 | 3 | 79 | 81 | ok |
| XAGUSD | 15M | 39 | 39 | 39 | 110 | 148 | ok |
| XAGUSD | 1H | 18 | 18 | 18 | 150 | 167 | ok |
| XAGUSD | 4H | 4 | 4 | 4 | 168 | 171 | ok |
| XAGUSD | 1D | 1 | 1 | 1 | 149 | 149 | ok |
| XAUUSD | 15M | 52 | 52 | 52 | 172 | 223 | ok |
| XAUUSD | 1H | 22 | 22 | 22 | 227 | 248 | ok |
| XAUUSD | 4H | 7 | 7 | 7 | 249 | 255 | ok |
| XAUUSD | 1D | 3 | 3 | 3 | 224 | 226 | ok |

### Double Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| BRENTCMDUSD | 15M | 123 | 123 | 123 | 1 | 123 | ok |
| BRENTCMDUSD | 1H | 29 | 29 | 29 | 126 | 154 | ok |
| BRENTCMDUSD | 4H | 12 | 12 | 12 | 155 | 166 | ok |
| BRENTCMDUSD | 1D | 2 | 2 | 2 | 124 | 125 | ok |
| XAGUSD | 15M | 84 | 84 | 84 | 167 | 250 | ok |
| XAGUSD | 1H | 36 | 36 | 36 | 253 | 288 | ok |
| XAGUSD | 4H | 11 | 11 | 11 | 289 | 299 | ok |
| XAGUSD | 1D | 2 | 2 | 2 | 251 | 252 | ok |
| XAUUSD | 15M | 98 | 98 | 98 | 300 | 397 | ok |
| XAUUSD | 1H | 35 | 35 | 35 | 399 | 433 | ok |
| XAUUSD | 4H | 17 | 17 | 17 | 434 | 450 | ok |
| XAUUSD | 1D | 1 | 1 | 1 | 398 | 398 | ok |

### Double Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| BRENTCMDUSD | 15M | 136 | 136 | 136 | 1 | 136 | ok |
| BRENTCMDUSD | 1H | 51 | 51 | 51 | 139 | 189 | ok |
| BRENTCMDUSD | 4H | 12 | 12 | 12 | 190 | 201 | ok |
| BRENTCMDUSD | 1D | 2 | 2 | 2 | 137 | 138 | ok |
| XAGUSD | 15M | 79 | 79 | 79 | 202 | 280 | ok |
| XAGUSD | 1H | 32 | 32 | 32 | 281 | 312 | ok |
| XAGUSD | 4H | 9 | 9 | 9 | 313 | 321 | ok |
| XAGUSD | 1D | 0 | 0 | 0 |  |  | ok |
| XAUUSD | 15M | 102 | 102 | 102 | 322 | 423 | ok |
| XAUUSD | 1H | 52 | 52 | 52 | 429 | 480 | ok |
| XAUUSD | 4H | 14 | 14 | 14 | 481 | 494 | ok |
| XAUUSD | 1D | 5 | 5 | 5 | 424 | 428 | ok |

### Triple Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| BRENTCMDUSD | 15M | 30 | 30 | 30 | 1 | 30 | ok |
| BRENTCMDUSD | 1H | 10 | 10 | 10 | 32 | 41 | ok |
| BRENTCMDUSD | 4H | 5 | 5 | 5 | 42 | 46 | ok |
| BRENTCMDUSD | 1D | 1 | 1 | 1 | 31 | 31 | ok |
| XAGUSD | 15M | 29 | 29 | 29 | 47 | 75 | ok |
| XAGUSD | 1H | 6 | 6 | 6 | 77 | 82 | ok |
| XAGUSD | 4H | 4 | 4 | 4 | 83 | 86 | ok |
| XAGUSD | 1D | 1 | 1 | 1 | 76 | 76 | ok |
| XAUUSD | 15M | 23 | 23 | 23 | 87 | 109 | ok |
| XAUUSD | 1H | 16 | 16 | 16 | 111 | 126 | ok |
| XAUUSD | 4H | 6 | 6 | 6 | 127 | 132 | ok |
| XAUUSD | 1D | 1 | 1 | 1 | 110 | 110 | ok |

### Triple Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| BRENTCMDUSD | 15M | 31 | 31 | 31 | 1 | 31 | ok |
| BRENTCMDUSD | 1H | 19 | 19 | 19 | 33 | 51 | ok |
| BRENTCMDUSD | 4H | 2 | 2 | 2 | 52 | 53 | ok |
| BRENTCMDUSD | 1D | 1 | 1 | 1 | 32 | 32 | ok |
| XAGUSD | 15M | 30 | 30 | 30 | 54 | 83 | ok |
| XAGUSD | 1H | 7 | 7 | 7 | 84 | 90 | ok |
| XAGUSD | 4H | 3 | 3 | 3 | 91 | 93 | ok |
| XAGUSD | 1D | 0 | 0 | 0 |  |  | ok |
| XAUUSD | 15M | 22 | 22 | 22 | 94 | 115 | ok |
| XAUUSD | 1H | 16 | 16 | 16 | 117 | 132 | ok |
| XAUUSD | 4H | 1 | 1 | 1 | 133 | 133 | ok |
| XAUUSD | 1D | 1 | 1 | 1 | 116 | 116 | ok |

### Head and Shoulders

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| BRENTCMDUSD | 15M | 36 | 36 | 36 | 1 | 36 | ok |
| BRENTCMDUSD | 1H | 7 | 7 | 7 | 39 | 45 | ok |
| BRENTCMDUSD | 4H | 3 | 3 | 3 | 46 | 48 | ok |
| BRENTCMDUSD | 1D | 2 | 2 | 2 | 37 | 38 | ok |
| XAGUSD | 15M | 34 | 34 | 34 | 49 | 82 | ok |
| XAGUSD | 1H | 6 | 6 | 6 | 83 | 88 | ok |
| XAGUSD | 4H | 4 | 4 | 4 | 89 | 92 | ok |
| XAGUSD | 1D | 0 | 0 | 0 |  |  | ok |
| XAUUSD | 15M | 34 | 34 | 34 | 93 | 126 | ok |
| XAUUSD | 1H | 16 | 16 | 16 | 129 | 144 | ok |
| XAUUSD | 4H | 4 | 4 | 4 | 145 | 148 | ok |
| XAUUSD | 1D | 2 | 2 | 2 | 127 | 128 | ok |

### Inverse Head and Shoulders

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| BRENTCMDUSD | 15M | 41 | 41 | 41 | 1 | 41 | ok |
| BRENTCMDUSD | 1H | 15 | 15 | 15 | 42 | 56 | ok |
| BRENTCMDUSD | 4H | 6 | 6 | 6 | 57 | 62 | ok |
| BRENTCMDUSD | 1D | 0 | 0 | 0 |  |  | ok |
| XAGUSD | 15M | 24 | 24 | 24 | 63 | 86 | ok |
| XAGUSD | 1H | 12 | 12 | 12 | 89 | 100 | ok |
| XAGUSD | 4H | 4 | 4 | 4 | 101 | 104 | ok |
| XAGUSD | 1D | 2 | 2 | 2 | 87 | 88 | ok |
| XAUUSD | 15M | 27 | 27 | 27 | 105 | 131 | ok |
| XAUUSD | 1H | 15 | 15 | 15 | 132 | 146 | ok |
| XAUUSD | 4H | 4 | 4 | 4 | 147 | 150 | ok |
| XAUUSD | 1D | 0 | 0 | 0 |  |  | ok |

