# Cold-chain delivery planner
A food cooperative loses produce to heat between the depot and its shops. Write `coldchain.py` (Python 3.12, standard library only) that simulates cargo temperature and spoilage, then picks the delivery plan that wastes the least food.

`python3 coldchain.py scenario.json` prints one JSON object. `scenario.example.json` shows every field. Times are minutes after midnight; the day may run past 1440 and the ambient profile then repeats.

## Physics
- The cargo has one temperature `T`, starting at `cargo_start_c` when the truck departs. It follows `dT/dt = (T_env - T) / tau`.
- While driving or waiting, `T_env` is `setpoint_c` and `tau` is `tau_closed_min`. During service at a stop the doors are open: `T_env` is the ambient temperature and `tau` is `tau_open_min`.
- `ambient_c` has 24 values. Value `h` applies from minute `60h` up to, but not including, minute `60(h+1)`.
- Quality `q` starts at 1 and follows `dq/dt = -k_ref_per_min * q10 ^ ((T - t_ref_c) / 10)`. It never goes below 0.
- Results must be within 0.1% of the exact solution, whatever the leg lengths.

## Plan
- `travel_min[i][j]` is the driving time from place `i` to `j`; place 0 is the depot and place `n` is the n-th shop. It may be asymmetric. Every shop is visited once. The return trip does not matter.
- A truck arriving before `open_min` waits with doors closed. Service then lasts `service_min`. Arriving after `deadline_min` is not allowed; arriving exactly at it is.
- A shop receives its `demand_kg` at the end of its service, with the quality at that moment. Its waste is `demand_kg * (1 - q)`, or all of `demand_kg` if `q < min_quality`.
- Choose the departure from `departures_min` and the order of shops that minimise total waste. If two plans differ by less than 0.000001 kg, prefer the earlier departure, then the order whose list of shop numbers is smaller.
- There are at most 8 shops and 6 departures. The answer must be the true optimum and take under 60 seconds.

## Output
`{"feasible": true, "departure_min", "order": [shop numbers], "total_waste_kg", "stops": [{"shop", "arrive_min", "start_min", "end_min", "temp_c", "quality", "waste_kg"}]}` with `temp_c` and `quality` at the end of service. If no plan meets every deadline: `{"feasible": false}`.

Invalid input (missing field, wrong type or size, non-finite number, zero or negative time constant, negative demand, duration or travel time) prints `{"error": "..."}` and exits with code 2, without a traceback.
