# Pattern extraction report

Generated: 2026-11-15 06:59:47

## 1. Totals

- Pattern types processed: **8**
- Images exported: **657**
- OHLCV CSV files exported (one per image): **657**

## 2. Per pattern

Numbering runs over the whole pattern folder (0001, 0002, ...); the **last number equals the total number of images** of that pattern.

| pattern | csv_files_processed | csv_files_with_error | images | csv_files_exported | confirmed | first_number | last_number | check |
|---|---|---|---|---|---|---|---|---|
| V-Top | 12 | 0 | 65 | 65 | 65 | 1 | 65 | OK |
| V-Bottom | 12 | 0 | 99 | 99 | 99 | 1 | 99 | OK |
| Double Top | 12 | 0 | 132 | 132 | 132 | 1 | 132 | OK |
| Double Bottom | 12 | 0 | 178 | 178 | 178 | 1 | 178 | OK |
| Triple Top | 12 | 0 | 39 | 39 | 39 | 1 | 39 | OK |
| Triple Bottom | 12 | 0 | 46 | 46 | 46 | 1 | 46 | OK |
| Head and Shoulders | 12 | 0 | 37 | 37 | 37 | 1 | 37 | OK |
| Inverse Head and Shoulders | 12 | 0 | 61 | 61 | 61 | 1 | 61 | OK |

Check: image count = CSV count = last image number for every pattern, no gaps in the numbering.

## 3. Images per timeframe and pattern

| timeframe | V-Top | V-Bottom | Double Top | Double Bottom | Triple Top | Triple Bottom | Head and Shoulders | Inverse Head and Shoulders | Total |
|---|---|---|---|---|---|---|---|---|---|
| 15M | 42 | 59 | 91 | 114 | 25 | 25 | 19 | 30 | 405 |
| 1H | 15 | 24 | 27 | 41 | 8 | 11 | 7 | 17 | 150 |
| 4H | 7 | 12 | 9 | 15 | 5 | 8 | 4 | 7 | 67 |
| 1D | 1 | 4 | 5 | 8 | 1 | 2 | 7 | 7 | 35 |
| Total | 65 | 99 | 132 | 178 | 39 | 46 | 37 | 61 | 657 |

## 4. Images per symbol (asset) and timeframe, all patterns together

| asset | 15M | 1H | 4H | 1D | Total |
|---|---|---|---|---|---|
| AAPLUSUSD | 141 | 47 | 21 | 14 | 223 |
| NFLXUSUSD | 146 | 54 | 24 | 11 | 235 |
| TSLAUSUSD | 118 | 49 | 22 | 10 | 199 |
| Total | 405 | 150 | 67 | 35 | 657 |

## 5. Detail per pattern, symbol and timeframe

### V-Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AAPLUSUSD | 15M | 14 | 14 | 14 | 1 | 14 | ok |
| AAPLUSUSD | 1H | 3 | 3 | 3 | 15 | 17 | ok |
| AAPLUSUSD | 4H | 2 | 2 | 2 | 18 | 19 | ok |
| AAPLUSUSD | 1D | 0 | 0 | 0 |  |  | ok |
| NFLXUSUSD | 15M | 14 | 14 | 14 | 20 | 33 | ok |
| NFLXUSUSD | 1H | 7 | 7 | 7 | 34 | 40 | ok |
| NFLXUSUSD | 4H | 2 | 2 | 2 | 41 | 42 | ok |
| NFLXUSUSD | 1D | 0 | 0 | 0 |  |  | ok |
| TSLAUSUSD | 15M | 14 | 14 | 14 | 43 | 56 | ok |
| TSLAUSUSD | 1H | 5 | 5 | 5 | 58 | 62 | ok |
| TSLAUSUSD | 4H | 3 | 3 | 3 | 63 | 65 | ok |
| TSLAUSUSD | 1D | 1 | 1 | 1 | 57 | 57 | ok |

### V-Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AAPLUSUSD | 15M | 27 | 27 | 27 | 1 | 27 | ok |
| AAPLUSUSD | 1H | 11 | 11 | 11 | 28 | 38 | ok |
| AAPLUSUSD | 4H | 4 | 4 | 4 | 39 | 42 | ok |
| AAPLUSUSD | 1D | 0 | 0 | 0 |  |  | ok |
| NFLXUSUSD | 15M | 21 | 21 | 21 | 43 | 63 | ok |
| NFLXUSUSD | 1H | 6 | 6 | 6 | 65 | 70 | ok |
| NFLXUSUSD | 4H | 6 | 6 | 6 | 71 | 76 | ok |
| NFLXUSUSD | 1D | 1 | 1 | 1 | 64 | 64 | ok |
| TSLAUSUSD | 15M | 11 | 11 | 11 | 77 | 87 | ok |
| TSLAUSUSD | 1H | 7 | 7 | 7 | 91 | 97 | ok |
| TSLAUSUSD | 4H | 2 | 2 | 2 | 98 | 99 | ok |
| TSLAUSUSD | 1D | 3 | 3 | 3 | 88 | 90 | ok |

### Double Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AAPLUSUSD | 15M | 29 | 29 | 29 | 1 | 29 | ok |
| AAPLUSUSD | 1H | 8 | 8 | 8 | 32 | 39 | ok |
| AAPLUSUSD | 4H | 2 | 2 | 2 | 40 | 41 | ok |
| AAPLUSUSD | 1D | 2 | 2 | 2 | 30 | 31 | ok |
| NFLXUSUSD | 15M | 39 | 39 | 39 | 42 | 80 | ok |
| NFLXUSUSD | 1H | 12 | 12 | 12 | 83 | 94 | ok |
| NFLXUSUSD | 4H | 5 | 5 | 5 | 95 | 99 | ok |
| NFLXUSUSD | 1D | 2 | 2 | 2 | 81 | 82 | ok |
| TSLAUSUSD | 15M | 23 | 23 | 23 | 100 | 122 | ok |
| TSLAUSUSD | 1H | 7 | 7 | 7 | 124 | 130 | ok |
| TSLAUSUSD | 4H | 2 | 2 | 2 | 131 | 132 | ok |
| TSLAUSUSD | 1D | 1 | 1 | 1 | 123 | 123 | ok |

### Double Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AAPLUSUSD | 15M | 44 | 44 | 44 | 1 | 44 | ok |
| AAPLUSUSD | 1H | 12 | 12 | 12 | 50 | 61 | ok |
| AAPLUSUSD | 4H | 4 | 4 | 4 | 62 | 65 | ok |
| AAPLUSUSD | 1D | 5 | 5 | 5 | 45 | 49 | ok |
| NFLXUSUSD | 15M | 38 | 38 | 38 | 66 | 103 | ok |
| NFLXUSUSD | 1H | 12 | 12 | 12 | 106 | 117 | ok |
| NFLXUSUSD | 4H | 4 | 4 | 4 | 118 | 121 | ok |
| NFLXUSUSD | 1D | 2 | 2 | 2 | 104 | 105 | ok |
| TSLAUSUSD | 15M | 32 | 32 | 32 | 122 | 153 | ok |
| TSLAUSUSD | 1H | 17 | 17 | 17 | 155 | 171 | ok |
| TSLAUSUSD | 4H | 7 | 7 | 7 | 172 | 178 | ok |
| TSLAUSUSD | 1D | 1 | 1 | 1 | 154 | 154 | ok |

### Triple Top

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AAPLUSUSD | 15M | 8 | 8 | 8 | 1 | 8 | ok |
| AAPLUSUSD | 1H | 3 | 3 | 3 | 9 | 11 | ok |
| AAPLUSUSD | 4H | 1 | 1 | 1 | 12 | 12 | ok |
| AAPLUSUSD | 1D | 0 | 0 | 0 |  |  | ok |
| NFLXUSUSD | 15M | 5 | 5 | 5 | 13 | 17 | ok |
| NFLXUSUSD | 1H | 4 | 4 | 4 | 19 | 22 | ok |
| NFLXUSUSD | 4H | 2 | 2 | 2 | 23 | 24 | ok |
| NFLXUSUSD | 1D | 1 | 1 | 1 | 18 | 18 | ok |
| TSLAUSUSD | 15M | 12 | 12 | 12 | 25 | 36 | ok |
| TSLAUSUSD | 1H | 1 | 1 | 1 | 37 | 37 | ok |
| TSLAUSUSD | 4H | 2 | 2 | 2 | 38 | 39 | ok |
| TSLAUSUSD | 1D | 0 | 0 | 0 |  |  | ok |

### Triple Bottom

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AAPLUSUSD | 15M | 4 | 4 | 4 | 1 | 4 | ok |
| AAPLUSUSD | 1H | 1 | 1 | 1 | 5 | 5 | ok |
| AAPLUSUSD | 4H | 2 | 2 | 2 | 6 | 7 | ok |
| AAPLUSUSD | 1D | 0 | 0 | 0 |  |  | ok |
| NFLXUSUSD | 15M | 10 | 10 | 10 | 8 | 17 | ok |
| NFLXUSUSD | 1H | 4 | 4 | 4 | 19 | 22 | ok |
| NFLXUSUSD | 4H | 3 | 3 | 3 | 23 | 25 | ok |
| NFLXUSUSD | 1D | 1 | 1 | 1 | 18 | 18 | ok |
| TSLAUSUSD | 15M | 11 | 11 | 11 | 26 | 36 | ok |
| TSLAUSUSD | 1H | 6 | 6 | 6 | 38 | 43 | ok |
| TSLAUSUSD | 4H | 3 | 3 | 3 | 44 | 46 | ok |
| TSLAUSUSD | 1D | 1 | 1 | 1 | 37 | 37 | ok |

### Head and Shoulders

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AAPLUSUSD | 15M | 4 | 4 | 4 | 1 | 4 | ok |
| AAPLUSUSD | 1H | 5 | 5 | 5 | 8 | 12 | ok |
| AAPLUSUSD | 4H | 2 | 2 | 2 | 13 | 14 | ok |
| AAPLUSUSD | 1D | 3 | 3 | 3 | 5 | 7 | ok |
| NFLXUSUSD | 15M | 8 | 8 | 8 | 15 | 22 | ok |
| NFLXUSUSD | 1H | 1 | 1 | 1 | 26 | 26 | ok |
| NFLXUSUSD | 4H | 0 | 0 | 0 |  |  | ok |
| NFLXUSUSD | 1D | 3 | 3 | 3 | 23 | 25 | ok |
| TSLAUSUSD | 15M | 7 | 7 | 7 | 27 | 33 | ok |
| TSLAUSUSD | 1H | 1 | 1 | 1 | 35 | 35 | ok |
| TSLAUSUSD | 4H | 2 | 2 | 2 | 36 | 37 | ok |
| TSLAUSUSD | 1D | 1 | 1 | 1 | 34 | 34 | ok |

### Inverse Head and Shoulders

| asset | timeframe | images | csv_files | confirmed | first_number | last_number | status |
|---|---|---|---|---|---|---|---|
| AAPLUSUSD | 15M | 11 | 11 | 11 | 1 | 11 | ok |
| AAPLUSUSD | 1H | 4 | 4 | 4 | 16 | 19 | ok |
| AAPLUSUSD | 4H | 4 | 4 | 4 | 20 | 23 | ok |
| AAPLUSUSD | 1D | 4 | 4 | 4 | 12 | 15 | ok |
| NFLXUSUSD | 15M | 11 | 11 | 11 | 24 | 34 | ok |
| NFLXUSUSD | 1H | 8 | 8 | 8 | 36 | 43 | ok |
| NFLXUSUSD | 4H | 2 | 2 | 2 | 44 | 45 | ok |
| NFLXUSUSD | 1D | 1 | 1 | 1 | 35 | 35 | ok |
| TSLAUSUSD | 15M | 8 | 8 | 8 | 46 | 53 | ok |
| TSLAUSUSD | 1H | 5 | 5 | 5 | 56 | 60 | ok |
| TSLAUSUSD | 4H | 1 | 1 | 1 | 61 | 61 | ok |
| TSLAUSUSD | 1D | 2 | 2 | 2 | 54 | 55 | ok |

