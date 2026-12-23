# Paper-trading desk with live updates
A training school wants students to practise trading with pretend money. There is no real broker and no real money. Python 3.12 standard library only.

`python3 app.py --port 8080 --db desk.db --seed seed.json` serves on 127.0.0.1. The seed loads only into an empty database. Data survives a restart.

`seed.example.json` shows the users. Send `Authorization: Bearer <token>`. Role `feed` sends prices, role `student` trades. Errors are JSON `{"error": "..."}`: 400 invalid input, 401 missing or unknown token, 403 wrong role, 404 unknown or someone else's order, 409 not possible now.

Money and prices are text with exactly 2 decimals, such as `"101.50"`, in and out. Prices are above 0. Use exact decimal arithmetic. Round half up to the cent.

## Prices
`POST /api/ticks` (feed) `{symbol, price, ts}`; `symbol` is 1 to 6 capital letters and `ts` a whole number. Returns `{"accepted": true}`. A tick whose `ts` is not above the last one for that symbol changes nothing and returns `{"accepted": false}`. `GET /api/prices` (anyone, no token) returns `{symbol: {price, ts}}`.

## Orders
- `POST /api/orders` (student) `{client_id, symbol, side, type, quantity, limit_price}`: `side` is `buy` or `sell`, `type` is `market` or `limit`, `quantity` a whole number above 0, `limit_price` only for limit orders, `client_id` text the student chooses. Returns 201 and `{id, client_id, symbol, side, type, quantity, limit_price, status, fill_price, fee}`. `fill_price` and `fee` are null until the order fills, and `limit_price` is null for market orders. `id` is a whole number rising by order. Sending a `client_id` that student already used returns 200 with the original order as it is now and does nothing else, even if other fields differ.
- A market order fills at once at the last price; with no price yet it is 409. A limit order fills at once if the last price allows it, otherwise it is `open`. A buy fills when the price is at or below its limit, a sell when it is at or above. The fill price is always the last price, never the limit.
- After each accepted tick, open orders for that symbol that now qualify fill, lowest `id` first.
- The fee is 0.1% of price times quantity, rounded to the cent, but at least 1.00. It is charged on every fill.
- An order that the student cannot cover is 409 and is not stored. A buy needs free cash for the cost plus fee; an open buy reserves cost plus fee at its limit price until it fills or is cancelled. A sell needs that many free shares; an open sell reserves them. A sell also needs free cash plus its proceeds to cover the fee, judged at the fill price or, if open, the limit price. No short selling, no negative cash.
- `DELETE /api/orders/<id>` cancels an open order and returns it with status `cancelled`. `GET /api/orders` returns `{items}`, the student's orders by id.

## Portfolio
`GET /api/portfolio` (student): `{cash, reserved_cash, positions, realised_pnl, equity}`.
- `cash` includes reserved cash. `positions` lists held symbols alphabetically as `{symbol, quantity, average_cost, market_value, unrealised_pnl}`.
- `average_cost` is the average price paid, without fees, shown to 4 decimals (round half up) but kept exact inside. Selling does not change it.
- `realised_pnl` is the profit on shares sold, against average cost, minus all fees paid so far. `equity` is cash plus market values. Round only when showing a value.

## Live updates
`GET /api/stream?token=<token>` is a server-sent event stream (`text/event-stream`). Every accepted tick is `event: price` with `{symbol, price, ts}`. Every new, filled or cancelled order is `event: order` with the order, sent only to its student; an order that fills at once sends one event. Events carry a rising `id`. A client that reconnects with a `Last-Event-ID` header first gets every event it missed, in order, without repeats, even after a server restart. A new client gets only new events. A slow or dead client must not hold up anyone else.

Everything must stay correct when many requests arrive at once.

## Page
`GET /` is a page where a student enters a token, sees live prices, portfolio and orders without reloading, and places or cancels orders. It must work on phones, use no outside resources and be safe against hostile text.
