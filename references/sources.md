# Where to look, by region

Read only the section for the trip's region. Search aggregator pages with WebSearch, and use WebFetch only on a specific URL you already have. Booking sites usually can't be scraped, so a search result that shows timings and fares is the evidence; keep its URL as `source`.

Search phrasing that works: `<from> to <to> train timings`, `<from> to <to> bus sleeper`, `<city> hotels near <venue>`. One query per leg and per city is enough in standard mode. Add the date only for flights and events.

## India (region "IN")
- Trains: IRCTC (book), ixigo, ConfirmTkt, RailYatri, erail.in (timetables, run days), etrain.info
- Buses: RedBus, AbhiBus, MakeMyTrip, EaseMyTrip, ixigo buses, zingbus, IntrCity. State buses: KSRTC (Kerala, Karnataka), TNSTC, MSRTC, APSRTC.
- Flights: Google Flights, MakeMyTrip, ixigo
- Stays: Booking.com, MakeMyTrip, Goibibo, OYO and Treebo for budget
- Local: Google Maps transit; Ola, Uber, Rapido for autos and cabs; city metro sites
- Rules of thumb: IRCTC opens 60 days ahead for most trains (older sources say 120; check), Tatkal opens one day before. Sunday and Monday trains between big cities and festival weeks sell out first. Vande Bharat and Shatabdi are chair cars (no berth). Night buses leave 17:00 to 23:00.
- Train classes the user may name: SL sleeper non-AC, 3A and 3E AC three-tier, 2A, 1A, CC chair car, 2S second sitting.

## Europe (EU)
- Trains: Trainline, Omio, national sites (DB, SNCF Connect, Trenitalia, Renfe, SBB), Rail Europe, Interrail for passes
- Buses: FlixBus, BlaBlaCar Bus, Omio
- Flights: Google Flights, Skyscanner, Kayak
- Stays: Booking.com, Airbnb, Hostelworld
- Local: Google Maps transit, city transit apps, Citymapper

## North America (NA)
- Trains: Amtrak, VIA Rail. Buses: Greyhound, FlixBus, Megabus. Flights: Google Flights, Skyscanner, Kayak.
- Stays: Booking.com, Airbnb, Expedia. Local: Google Maps, transit agency sites, Uber, Lyft.

## East and Southeast Asia (ASIA)
- Japan: Navitime, Jorudan, Japan Rail Pass sites, Klook. China: Trip.com, 12306. Korea: Korail, Kakao. Thailand and Vietnam: 12Go, Baolau, Bookaway, 12Go for buses and boats.
- Flights: Google Flights, Skyscanner, Trip.com. Stays: Agoda, Booking.com. Local: Google Maps, Grab, Gojek.

## Everywhere else, or a mixed trip (default)
- Rome2rio for what modes exist and rough times, then Omio or Bookaway or 12Go, then the national rail or bus operator.
- Flights: Google Flights, Skyscanner. Stays: Booking.com, Agoda, Airbnb. Local: Google Maps.

## Link patterns the script generates automatically
Google Maps directions and place search, Rome2rio, Google Flights, Booking.com search for the city and dates, and for India IRCTC, ixigo and RedBus. Do not hand-write these. Put a direct URL in `url` only when research found one that is more specific, such as a train page or a hotel page.
