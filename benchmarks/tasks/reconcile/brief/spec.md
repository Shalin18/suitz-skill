# Payment reconciliation for an exporter
A small exporter matches bank payments to invoices by hand and loses money on mistakes. Write `reconcile.py` (Python 3.12, standard library only).

`python3 reconcile.py invoices.csv payments.csv` prints one JSON object. Files are UTF-8, possibly with a byte-order mark. Columns may be in any order. The example files show them.

## Reading
- Amounts are text. If both `.` and `,` appear, the last one is the decimal mark. If only one of them appears, once, with exactly 3 digits after it, it is a thousands mark; otherwise a single mark is the decimal mark. A mark that appears more than once is a thousands mark. Spaces, no-break spaces and apostrophes are thousands marks too. Use exact decimal arithmetic.
- An invoice number is `INV-` plus digits. In payment text it may be written in any case, with a space, `-`, `/`, `#` or nothing after `INV`, and with or without leading zeros. `INV-00042`, `inv 42` and `INV#0042` are the same. `INV-421` is not `INV-42`.
- A row with an unreadable amount, a zero or negative amount, a missing `currency`, or for invoices a missing or repeated number, is skipped and listed in `rejected` as `{"file": "invoices" | "payments", "line": line number in the file with the header as 1, "reason": text}`. For a repeated invoice number the first row is kept. Quoted fields may contain line breaks; use the line where the row starts.

## Matching
Take payments in order of `date` (YYYY-MM-DD), then file order.
1. A payment whose `bank_ref` was already seen is a duplicate. It is not applied.
2. Find the invoice numbers in its `text`. Ignore unknown ones and those in another currency. If none remain, the payment is unmatched.
3. Apply the money to those invoices in the order they appear in the text, each up to what it still owes. What is left over is credit for that customer.
4. Bank fees: if after all payments an invoice still owes something, but no more than 0.5% of its amount and no more than 25.00, and at least one payment was applied to it, the rest is written off as a fee.

## Output
Money is text with two decimals and a `.`, in the row's currency.
- `invoices`: in file order, `{"number": as in the file, "customer", "currency", "amount", "paid", "fee_written_off", "outstanding", "status"}`. Status is `paid` (nothing outstanding), `partial` or `open` (nothing paid).
- `credits`: `{"customer", "currency", "amount"}`, one per customer and currency, sorted by both. The customer is that of the first matched invoice.
- `unmatched` and `duplicates`: lists of `bank_ref` in processing order.
- `rejected`: invoices first, then payments, by line.
- `totals`: per currency, sorted, `{"currency", "invoiced", "received", "applied", "fees", "credit", "unmatched", "outstanding"}`. `received` excludes duplicates. `received = applied + credit + unmatched` and `invoiced = applied + fees + outstanding` must hold exactly.

A missing file or column prints `{"error": "..."}` and exits with code 2. Files with 100,000 rows each must finish in under 30 seconds.
