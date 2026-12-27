# Zippto Night Owl — Data Quality Audit

## 1. Objective

This audit documents the data-quality issues identified in the raw
Zippto Night Owl dataset, the cleaning decisions applied, and the
validation evidence obtained after processing.

The cleaning pipeline processes orders and supporting customer,
store, rider and experiment-assignment datasets.

## 2. Raw-to-cleaned reconciliation

| Metric | Rows |
|---|---:|
| Raw order transaction rows | 340,249 |
| Duplicate rows removed | 3,702 |
| Test orders removed | 900 |
| Remaining transaction rows | 335,647 |
| Delivered transactions | 316,981 |
| Refund transactions | 10,005 |
| Cancelled transactions | 8,661 |

Reconciliation:

`340,249 - 3,702 - 900 = 335,647`

The remaining transaction rows reconcile:

`316,981 + 10,005 + 8,661 = 335,647`

## 3. Data-quality issues and cleaning actions

| Issue | Affected rows | Cleaning action | Before | After |
|---|---:|---|---|---|
| Duplicate order records | 3,702 | Checked duplicate transaction details and normalized timestamps, then retained one record per order ID | 3,702 excess rows | 0 duplicate IDs in delivered orders |
| Test orders | 900 | Excluded records marked as test orders | 900 test rows present | 0 test orders retained |
| Inconsistent city names | 57,029 | Standardized known aliases to four canonical city names | 9 spellings | 4 canonical names |
| UTC timestamps | 102,224 | Converted legacy POS UTC timestamps to Asia/Kolkata (IST) | UTC timestamps | IST timestamps |
| Transaction types mixed in orders | 335,647 | Created separate delivered-order and refund datasets while retaining all transaction statuses in the cleaned master dataset | Mixed statuses | Delivered and refund datasets separated; cancelled rows retained in master dataset |
| Refund linkage | 10,005 | Removed the `-R` suffix to identify original order IDs and checked that every refund links to a delivered order | Refund IDs | 10,005 linked refunds |

**City spelling note:** The raw city spelling counts were:
- bengaluru: 91,924
- bangalore: 11,578
- blr: 11,501
- mumbai: 88,416
- bombay: 15,687
- gurugram: 51,728
- gurgaon: 9,228
- hyderabad: 51,152
- hyd: 9,035

These were mapped to Bengaluru, Mumbai, Gurugram and Hyderabad.
City standardization changes labels, not transaction counts.

## 4. City standardization — before and after

| Canonical city | Raw rows across aliases | Cleaned transaction rows |
|---|---:|---:|
| Bengaluru | 115,003 | 113,433 |
| Mumbai | 104,103 | 102,716 |
| Gurugram | 60,956 | 60,086 |
| Hyderabad | 60,187 | 59,412 |
| **Total** | **340,249** | **335,647** |

The reduction between raw and cleaned city totals is explained by
duplicate and test-order removal.

## 5. Timestamp normalization

The source data contains timestamps from two systems:

- App timestamps: treated as naive IST timestamps.
- Legacy POS timestamps: treated as UTC and converted to IST.

The pipeline converted 102,224 legacy POS timestamp rows.

Validation results:
- Missing converted timestamps: 0
- Minimum delivered-order timestamp: 2026-08-03 06:00:31
- Maximum delivered-order timestamp: 2026-11-22 23:59:33

## 6. Duplicate investigation

The raw duplicate investigation identified:

- Repeated order IDs: 3,702
- Rows involved: 7,404
- Duplicate pairs with matching normalized IST timestamps: 3,702
- Duplicate pairs with differing timestamps: 0
- Duplicate pairs with identical transaction details: 3,702
- Duplicate pairs with conflicting transaction details: 0

The cleaning pipeline checks business fields and normalized timestamps
before retaining one copy of each repeated order ID.

## 7. Refund validation

- Refund rows: 10,005
- Refunds linked to delivered original orders: 10,005
- Unmatched refunds: 0

Refund records are retained separately from delivered orders.
Refund financial treatment is documented separately in the unit
economics methodology.

## 8. Final validation results

| Validation | Result |
|---|---:|
| Delivered orders | 316,981 |
| Duplicate delivered order IDs | 0 |
| Non-delivered statuses in delivered dataset | 0 |
| Missing delivered-order timestamps | 0 |
| Refunds linked to delivered orders | 10,005 / 10,005 |
| Experiment assignments | 42,000 |
| Customers | 42,000 |
| Stores | 28 |
| Unmapped raw city values | 0 |
| Missing raw city values | 0 |

The experiment assignment dataset contains:
- Control: 20,902 users
- Free delivery: 21,098 users

## 9. Validation approach

The following scripts were executed after the cleaning pipeline:

```powershell
python -m src.zippto.clean_data
python -m src.zippto.validate_cleaned
python -m src.zippto.validate_duplicates


