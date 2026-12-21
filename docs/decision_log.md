# Decision log: HarvestIQ Release 1.0 (Kotgarh Hills Apple Growers Society)
 
**Project:** HarvestIQ Phase 1: Data Foundation and Market Analytics (Team 20, LogicVeda Technologies)  
**Client Contact:** Ms. Nisha Thakur, Manager, Kotgarh Hills Apple Growers Society  
**Reference Documents:** BRD `LV/DEL/BRD/2026-158 v1.0`, Twelve-Monthly Files (Dec 2025 – Nov 2026), Weekly Patti Summary Format  
**Questions Sent:** 15 Dec 2026 (by Ankita Debnath, on behalf of Team 20)  
**Client Reply Received:** 15 Dec 2026 (from Ms. Nisha Thakur, covering Q1–Q23)  
**Client Replies Received:** 21 Dec 2026, 12:42 (Ms. Thakur: change requests CR1 and gross price)  
**Last Updated:** 21 Dec 2026 (after client replies)  
 
---
 
## Summary & Status Definitions
 
* **Agreed:** Confirmed in writing by the client on 15 Dec 2026 (D1-D13) or 21 Dec 2026 (D14-D19). Locked into pipeline rules.
* **Assumption:** Client marked as *"not decided"* in the 15 Dec 2026 reply; Team 20 proceeds on this working assumption unless revised by the client before design sign-off (19 Dec 2026).
* **Open:** Pending clarification from client or domain SMEs (Mr. Verma, Mr. Negi, Mr. Chauhan) with tracked due dates.
 
---
 
## 1. Agreed by the Client (19 Decisions)
 
| ID | Category | Question Ref | Decision | Effect on the Pipeline |
|---|---|---|---|---|
| **D1** | `[Monthly files]` | Q1 | A rate can be per quintal where `AMOUNT` agrees with that reading (approx. 144 rows, including 36 below Rs 5,000). | Rate basis inferred from `AMOUNT`; unit correction logged per row. |
| **D2** | `[Monthly files]` | Q3 | The 58 rows where `AMOUNT` matches no unit reading are listed and excluded from price measures until confirmed. | Routed to quarantine table with explicit exclusion reason. |
| **D3** | `[BRD]` | Q4 | `FREIGHT` / `COMMISSION` columns win over `REMARKS`; `REMARKS` is used only when the respective column is blank. | Strict deduction parsing priority rule. |
| **D4** | `[Monthly files]` | Q5 | Freight written as `"120"` means Rs 120 per box. | Freight unit normalisation rule. |
| **D5** | `[Monthly files]` | Q7 | `Collection` and `Purchase` rows (no market or `"Society shed"`) are member receipts, set aside from sales measures. | Excluded from sales metrics with set-aside reason: `member_receipt`. |
| **D6** | `[Monthly files]` | Q8 | Keep one copy of each exact duplicate row (45 extra rows removed); set aside all 14 `TEST` / `Demo` / `test entry` rows. | Deduplication step followed by test-row filter. |
| **D7** | `[Monthly files]` | Q12 | `EL`, `XL`, and `Extra Large` map to one unified size grade (`EL/XL`). | Size dimension standardisation mapping. |
| **D8** | `[Monthly files]` | Q13 | `"Azadpur"` = `"Delhi Azadpur"`; `"Bhattakufar"` = `"Shimla (Bhattakufar)"`. | Market name normalisation mapping. |
| **D9** | `[BRD]` | Q14 | `TXN_DATE` is treated as the dispatch date. | Payment delay calculated as `PAY_DATE - TXN_DATE`. |
| **D10** | `[Monthly files]` | Q15 | `PAY_DATE` is the date full net amount was received; blank `PAY_DATE` (114 rows) = unpaid. | Payment status flag (`Paid` vs `Unpaid`). |
| **D11** | `[BRD]` | Q19 | CA store is treated as a separate market, compared against the Azadpur modal price in the sale month. Both Adani CA store and Bangalore buyer count under CA store. | Market dimension & benchmark comparison rule. |
| **D12** | `[Report formats]` | Q21 | Weekly report expands beyond Azadpur, Parala, and Bhattakufar to include Chandigarh and CA store, split by variety and size. | Updated weekly patti report schema. |
| **D13** | `[Report formats]` | Q22 | `Kg` is summed (total); all other price/realisation figures are kg-weighted averages; deductions are expressed in Rs/kg. | Core aggregation & measure definitions. |
| **D14** | `[Report formats]` | Gross price request, 21 Dec | Net price per kg is the main comparison between markets (amount the grower receives). Gross price is also shown, clearly labelled, alongside it. Agreed by N. Thakur on 21 Dec 12:42, replying to the President's request. | Dashboard switch: gross, net or both. Labels must make the difference obvious to members, for example "Gross price per kg (before deductions)" and "Net price per kg (after commission, freight and labour)". |
| **D15** | `[BRD]` | CR1, 21 Dec | The member page is included in the January release on the condition that the sale-to-member mapping is complete by **28 Dec 2026**. If not, the page moves to Release 2.0 and Ms. Thakur is told the same day. | Release decision point on 28 Dec. |
| **D16** | `[BRD]` | CR1, 21 Dec | Access: each member gets a unique code and a private PIN, and sees member codes only, with no names, phone numbers or villages. | Access control; privacy tests; PIN issue method still to agree (O7). |
| **D17** | `[BRD]` | CR1, 21 Dec | Society average = kg-weighted average net price per kg for the same variety, size and week. | Measure definition for the member page. |
| **D18** | `[BRD]` | CR1, 21 Dec | R15 (share of each size by variety) moves to Release 2.0. Acceptable to the client. | Plan change. See A11 for the case where the member page moves. |
| **D19** | `[BRD]` | CR1, 21 Dec | The sale-to-member mapping (TXN_NO to member code) will be built from the Collection and Purchase records (client instruction). **Not started: the week 2 step creates member codes only and does not link any sale to a member.** | New mapping task; inputs needed from the client in O7. |
 
---
 
## 2. Working Assumptions (12 Items — Client: "Not Decided" or Not Stated)
 
| ID | Category | Question Ref | Working Assumption | Revisit Trigger / Milestone |
|---|---|---|---|---|
| **A1** | `[Monthly files]` | Q2 | Per-box rate ÷ 24 = rate per kg across kg, box, and crate rows. | Client confirmation before pipeline freeze. |
| **A2** | `[BRD]` | Q6, Q17 | Chandigarh is compared with the Chandigarh Agmarknet public market when available; otherwise listed as unmatched. | BRD open point 1 closes (due **19 Dec 2026**). |
| **A3** | `[BRD]` | Q6 | Labour deduction is Rs 25 per 24 kg of quantity on kg and crate rows when blank. | Client confirmation before design sign-off. |
| **A4** | `[Monthly files]` | Q9 | Rows sharing a `TXN_NO` (after removing exact duplicates) are treated as separate lots. | Client confirmation. |
| **A5** | `[Monthly files]` | Q10 | `"Kapoor Fruit Company"` and `"Azadpur - Kapoor Fruit Co (agent)"` are kept separate (NOT merged) until an agent master list is provided. | Client confirmation / agent master receipt. |
| **A6** | `[Monthly files]` | Q11 | Variety mapping follows BRD Section 8: `Royal / RD / Delicious / Royal Delicious`; `Red Gold / RG`; `Gala / Galla / Royal Gala`; `Granny / GS / Granny Smith`; `Golden` separate. | Client confirmation (specifically verifying `RG` = Red Gold). |
| **A7** | `[Monthly files]` | Q16 | Payment dates earlier than `TXN_DATE` (21 rows) are retained as recorded and flagged in data quality checks. | Client confirmation. |
| **A8** | `[BRD]` | Q18 | Missing daily public prices fall back to the previous trading day only when explicitly marked; frequency is logged. | Review in data quality report. |
| **A9** | `[Report formats]` | Q20 | Weekly reporting buckets are defined using `TXN_DATE` (team choice). | Client confirmation. |
| **A10** | `[BRD]` | Q23 | Dashboard performance target tested on a standard Android phone over a 4G connection (plus <5s first-screen load on laptop). | Dashboard QA & release testing. |
| **A11** | `[BRD]` | CR1 reply, 21 Dec | R15 stays in Release 1.0 if the member page moves to Release 2.0 (the client did not say what happens to R15 in that case). | Confirm with the client with the O7 reply. |
| **A12** | `[Monthly files]` | Week 2 review | The 5 receipt rows with no member code (4 Purchase, 1 Collection) carry the placeholder `F-UNK`. It is **not a member identity**: these rows are unresolved, cannot be linked to any member, are not counted in `dim_member` (90 member codes) and are listed in the data quality note. The 111 farmer rows are 108 member receipts plus 3 exact duplicates of receipts (2 Collection, 1 Purchase); duplicates are set aside before receipts. | Client confirmation; row ids listed in `logs/unit_log.md`. |
 
---
 
## 3. Open Points Requiring Follow-Up (6 Items)
 
O5 (gross price) and O6 (member page request) were closed on 21 Dec 2026 and are recorded as decisions D14 to D19.
 
| ID | Category | Question Ref | Open Point Description | Action Owner | Due Date |
|---|---|---|---|---|---|
| **O1** | `[BRD]` | Q6 | Default freight rate for Chandigarh and CA store when blank (Q6 reply covered market comparison only). | N. Thakur (Client) | Next question list |
| **O2** | `[BRD]` | Q17 | Official Agmarknet public market mapping for Chandigarh (client noted Mr. Pawan Negi will be consulted). | Client / P. Negi | **19 Dec 2026** (list in Friday note if open) |
| **O3** | `[BRD]` | Q19 | Exact formula for CA store benchmark (*"Azadpur modal price in the sale month"*, e.g. monthly mean of daily modal prices). | N. Thakur (Client) | Before measures build |
| **O4** | `[BRD]` | Q19 | BRD Open Point 4: Valuation rule for CA store sales, including handling of storage charges. | R. Chauhan (SME) | **22 Dec 2026** |
| **O7** | `[BRD]` | CR1 (D19) | Inputs needed to build the TXN_NO to member code mapping from the Collection and Purchase records. The 108 receipts (90 member codes) total about 168,240 kg against about 2,108,160 kg in the loaded sales rows, and the two share no lot, truck or dispatch number, so the receipts alone can link only a small part of the sales. Needed: (1) any register showing which member's apples went into which dispatch or sale; (2) if none exists, the rule the society uses to allocate sales to members (for example first in first out by variety and grade, or share of kg delivered); (3) the member for each of the 5 receipt rows without a code; (4) how PINs are issued; (5) how to treat sales that cannot be linked. | N. Thakur (Client) | Reply requested by **24 Dec 2026** |
| **O8** | `[BRD]` | CR1 (D15) | Checkpoint: is the mapping complete? If yes, the member page stays in the January release; if not, move it to Release 2.0 and tell Ms. Thakur the same day. | Team 20 | **28 Dec 2026** |
 
