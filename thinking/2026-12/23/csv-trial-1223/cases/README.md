The test cases of csv-trial: each folder has in.csv (the worker gets it) and want.csv (it never does).

in.csv columns: `order_id,date,customer,email,type,amount`; type is `order` or `refund`; amount is
always positive with 2 decimals. want.csv columns: `email,customer,orders,total`.

| # | rule of a right out.csv |
|---|---|
| 1 | one customer = one email; letter case and outer spaces are ignored; output it in lower case |
| 2 | customer = the name on that customer's first row |
| 3 | the same order_id twice with the same type is one line: count it once (orders and refunds) |
| 4 | a refund subtracts from total and is not counted in orders |
| 5 | total has 2 decimals and may be zero or negative |
| 6 | real CSV quoting (commas and quotes in names) |

Row order is not judged; numbers are compared by value.

| case | rows | what it tries |
|---|---|---|
| quoted | 8 | commas and doubled quotes in names |
| duplicate | 12 | one customer under several email and name spellings, one repeated line |
| refund | 24 | refunds mixed with spellings and repeated lines, 4 to 6 lines per customer; negative totals, a customer with only a refund |
| unseen | 18 | all of it mixed; its wrong rows are never printed: do not tune on it |

`python3 -B make_want.py` rewrites every want.csv.
