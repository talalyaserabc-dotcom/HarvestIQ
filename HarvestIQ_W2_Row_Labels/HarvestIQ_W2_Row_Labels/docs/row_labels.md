# Row labels: loaded, loaded with correction, set aside

Every row in the raw table has exactly one label in the `status` column:

| Label | Meaning | Rows (12 files) |
|---|---|---|
| `loaded` | Used as received | 186 |
| `loaded_with_correction` | Used, after one or more stated corrections (listed in the corrections table) | 1,202 |
| `set_aside` | Not used, with a written reason in the set-aside table | 167 |
| **Total** | | **1,555** |

The status column starts blank for every row (blank = 1,555 = total rows). After labelling, blank = 0 and the three labels add up to 1,555.

## Set-aside reasons (table `set_aside`)

| Reason code | Rows | Written reason | Rule |
|---|---|---|---|
| exact_duplicate | 45 | Exact duplicate: every column is identical to an earlier row, which is the copy kept (the table also names that row in `duplicate_of`) | D6 |
| test_row | 14 | Test or demo entry: the party name is TEST, Demo or test entry | D6 |
| member_receipt | 108 | Member receipt: a Collection or Purchase row, which is not a sale | D5 |
| unreadable_date | 0 | Unreadable date: TXN_DATE does not match any accepted format | BRD R3 |

A row gets the first reason that applies, in the order above, so a repeated receipt is set aside as `exact_duplicate`.

## Stated corrections (table `corrections`)

Each change is recorded with the row id, field, value as received, new value, rule and reason. The raw values in `raw_pattis` are never changed.

| Field | Rule | Change | Changes |
|---|---|---|---|
| MARKET | D8 | Delhi Azadpur to Azadpur; Shimla (Bhattakufar) to Bhattakufar | 350 |
| GRADE | D7 | EL and Extra Large to XL | 152 |
| GRADE | SIZE-MAP | Large to L, Medium to M, Small to S, Extra Small to ES, Pitto to Pittu | 573 |
| VARIETY | A6 (assumption) | Royal, RD, Delicious to Royal Delicious; RG to Red Gold; Galla, Royal Gala to Gala; Granny, GS to Granny Smith | 847 |

1,922 changes on 1,202 rows. Dates in four formats are parsed and are not counted as corrections; an unreadable date is set aside (assumption A13).

## Count query (`sql/status_counts.sql`)

Run in DuckDB over the raw table. The first line of the result is the blank count.

```sql
SELECT status, rows
FROM (
    SELECT CASE WHEN status IS NULL OR status = '' THEN '(blank)' ELSE status END AS status,
           COUNT(*) AS rows
    FROM raw_pattis
    GROUP BY 1
)
ORDER BY CASE status WHEN '(blank)' THEN 0 WHEN 'loaded' THEN 1 WHEN 'loaded_with_correction' THEN 2 ELSE 3 END;
```

Checks that stop the run if they fail: blank count after labelling is 0; the three labels add up to the total rows; every row id is unique; every set-aside row has a written reason, and the set-aside table matches the status count; the corrections table matches the `loaded_with_correction` rows.
