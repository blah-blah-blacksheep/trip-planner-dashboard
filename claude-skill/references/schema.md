# trip.json schema

Write the file once, fill it as research comes in, then run the script. Unknown fields stay out; nothing is invented to fill a gap. Dates are `YYYY-MM-DD`, times `HH:MM` in 24 hours, local time.

```json
{
  "title": "Kerala Trip Plan",
  "region": "IN",
  "currency": "INR",
  "travellers": 1,
  "assumptions": ["short strings listing every guess you made"],
  "stops": [
    {
      "city": "Trivandrum",
      "from": "2026-12-16", "to": "2026-12-19",
      "nights": 4,
      "note": "free text shown on the card",
      "event": {"name": "IFFK", "from": "2026-12-11", "to": "2026-12-18"},
      "fixed": [{"label": "Wedding", "from": "2026-12-13 18:00", "to": "2026-12-13 22:00"}],
      "venue": {"name": "Tagore Theatre, Thiruvananthapuram", "maps_q": "optional better Maps query"},
      "stay": [{"name": "Hotel X", "area": "Vazhuthacaud", "per_night": 2500, "url": "direct page", "pick": true}],
      "local": [{"label": "Station to venue", "from": "origin place", "to": "destination place", "mode": "transit|walking|driving|bicycling", "est_cost": 100}]
    }
  ],
  "legs": [
    {
      "date": "2026-12-15", "from": "Bangalore", "to": "Trivandrum",
      "region": "optional override for this leg",
      "note": "optional",
      "options": [
        {"mode": "bus|train|flight|ferry|car", "name": "VKV AC sleeper", "dep": "17:30", "arr": "06:05",
         "arr_date": "2026-12-16", "fare": 1290, "class": "SL/3A", "runs": "daily",
         "note": "short", "url": "direct page found in research", "source": "site name", "pick": true}
      ]
    }
  ],
  "booking_order": [{"what": "Dec 13 train", "why": "Sunday trains fill first"}],
  "alternates": [{"for": "Dec 15", "text": "only used when the original ask cannot work"}],
  "sources": [{"title": "page title", "url": "https://..."}]
}
```

Rules the script relies on
- `fare` is per person. The script multiplies it by `travellers`. `per_night` is per room, not multiplied.
- Mark exactly one option per leg and one stay per city with `pick: true`. The first is used if none is marked.
- `arr_date` is needed whenever arrival is on a different day than departure.
- `fixed` entries make the clash checker test arrival and departure times against that commitment.
- `event` makes the checker report how many event days the stay covers.
- Leave `booking_order` out and the script derives one (trains first, then flights, then buses, then stays).
- Any option with neither `url` nor `source` is flagged as unverified.
