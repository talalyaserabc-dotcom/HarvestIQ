# Row status log

Before labelling: (blank) 1555
After labelling: loaded 186, loaded_with_correction 1202, set_aside 167

Total rows: 1555. Labels add up: 1555 = 1555, blank = 0.

| Reason code | Rows | Written reason | Rule |
|---|---|---|---|
| exact_duplicate | 45 | Exact duplicate: every column is identical to an earlier row, which is the copy kept | D6 |
| member_receipt | 108 | Member receipt: a Collection or Purchase row, which is not a sale | D5 |
| test_row | 14 | Test or demo entry: the party name is TEST, Demo or test entry | D6 |

Corrections: 1922 changes on 1202 rows.

| Field | Rule | Changes |
|---|---|---|
| GRADE | D7 | 152 |
| GRADE | SIZE-MAP | 573 |
| MARKET | D8 | 350 |
| VARIETY | A6 | 847 |

Dates in four formats are parsed, not counted as corrections; an unreadable date is set aside.
