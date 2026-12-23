# Village microgrid scheduler
A village runs on solar panels, a battery and a diesel generator. Fuel is costly and arrives rarely. Write `microgrid.py` (Python 3.12, standard library only) that finds the cheapest hourly schedule.

`python3 microgrid.py site.json` prints one JSON object. `site.example.json` shows every field. Each value in `load_kw` and `solar_kw` is constant for one hour, so kW and kWh are equal per step.

## Rules for each hour
- `load = solar_used + diesel + discharge - charge + unserved`, with `0 <= solar_used <= solar` and `0 <= unserved <= load`. Extra solar may be thrown away.
- Battery energy: `soc_next = soc + charge * charge_eff - discharge / discharge_eff`, always between `soc_min_kwh` and `capacity_kwh`. `charge` is at most `max_charge_kw` and `discharge` at most `max_discharge_kw`, never both above zero in one hour. It starts at `soc_start_kwh` and must end at `soc_end_min_kwh` or more.
- The generator is off (0 kW) or on between `min_kw` and `max_kw`. An hour on costs `fixed_cost + cost_per_kwh * diesel`. Each switch from off to on costs `start_cost`. It is off before hour 0.
- Unserved energy costs `unserved_cost_per_kwh`.
- The generator may charge the battery.

## Goal
Minimise the total cost. The result must cost no more than 1% above the true minimum, for up to 72 hours, in under 60 seconds. Every rule must hold to within 0.000001.

## Output
`{"feasible": true, "total_cost", "hours": [{"solar_used", "diesel", "charge", "discharge", "unserved", "soc", "on"}]}` with `soc` at the end of the hour and `on` true or false. If no schedule can meet the battery's ending level: `{"feasible": false}`.

Invalid input (missing field, wrong type, lists of different or zero length, non-finite or negative number, efficiency outside (0, 1], start level outside the battery's limits, `min_kw` above `max_kw`) prints `{"error": "..."}` and exits with code 2, without a traceback.
