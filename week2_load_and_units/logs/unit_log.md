# Unit and farmer-code log

Standard unit: **kg** (BRD requirement R5, business rule 1).

| Unit in the files | Rows (loaded) | Conversion |
|---|---|---|
| boxes | 556 | x 24 kg |
| crates | 145 | x 20 kg |
| kg | 687 | x 1 kg |

Rows in clean table: 1388. Total quantity: 2,108,160 kg.
Unit column after conversion: ['kg'].
Farmer rows in the raw table: 111. Their outcome: 108 member_receipt, 3 exact_duplicate. No farmer code appears in the clean sales table, because member receipts are set aside from sales.
Member codes (written to dim_member.parquet, codes only): 90.
Unresolved rows: 5 receipt rows have no member code in the file and carry the placeholder F-UNK. The placeholder is not a member identity; these rows cannot be linked to any member. Types: 4 Purchase, 1 Collection. Row ids: KHAGS_pattis_2026_08:84, KHAGS_pattis_2026_08:110, KHAGS_pattis_2026_08:277, KHAGS_pattis_2026_09:3, KHAGS_pattis_2026_09:135.
Personal columns (MOBILE, VILLAGE) present: no. Farmer names present: no.
