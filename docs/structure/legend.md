# Legend

The terms used in this project, mapped to WeRoad's own vocabulary and to the
names in the code. When a WeRoad term differs from ours, the code uses ours
in the domain and WeRoad's only inside the WeRoad adapter and client.

## Trips

| Our term | WeRoad term (API) | Meaning | Example |
|---|---|---|---|
| **Trip** | `travel` | A trip product: an itinerary with a fixed number of days, sold on several dates. Identified by its `slug`. | "Azzorre Trekking: avventure a piedi tra vulcani e oceano", 8 days, slug `azzorre-sao-miguel-tour-8-giorni` |
| **Departure** | `tour` | One dated occurrence of a trip, with its own price, discount and booking status. A trip has many departures. | The Azzorre Trekking departing 2027-04-02, returning 2027-04-09, €1,709 (−5%) |
| **Trip page** | `/viaggi/{slug}` | The public web page of a trip. | `https://www.weroad.it/viaggi/azzorre-sao-miguel-tour-8-giorni` |
| **Price** | `price.EUR` | What WeRoad charges for the departure, after any discount. Excludes flights and the Cassa comune. | 1709 |
| **Base price** | `basePrice.EUR` | The price before the discount. | 1799 |
| **Discount** | `discountPercentage` | The percentage between base price and price; `null` when the departure is not discounted. | 5 |
| **Promotion** | `discountType.displayName`, `basePriceLabel` | The commercial name of the discount campaign. | "Black Friday!" |
| **Sales status** | `salesStatus` | Whether and how the departure can be booked. Seen so far: `PLANNED`, `CONFIRMED`, `ALMOST_FULL`, `WAITING_LIST`. Our reading of them, inferred from the names and not stated by WeRoad: open but not yet confirmed; confirmed to run; few seats left; full, you can only queue. | `PLANNED` |
| **Age bracket** | `ageBadge` | The age range of the group for that departure. A traveller fits when their age is inside, bounds included. None means open to all. | `25-35` |
| **Departure reference** | (ours) | A short id that groups the report rows of the same departure (one row per origin). | `D017` |
| **Cassa comune** | `moneyPot` | A shared fund each traveller hands to the coordinator on site, for fuel, entrances, tips, group activities. Paid on top of the price; the amount is approximate and stated in prose. | "circa 210 euro" |
| **Meeting time / place** | FAQ "Quali sono i dettagli di incontro e partenza…" | When and where the group meets on day 1. Stated in prose in the trip's FAQ. | 18:00, São Miguel |
| **Coordinator** | `coordinator` | The WeRoad traveller who leads the group. | |
| **Arrival airport** | `airports.outboundArrivalCode` | The airport to fly *to* for the start of the trip (IATA code). | `PDL` |
| **Return airport** | `airports.inboundDepartureCode` | The airport to fly home *from* at the end of the trip. | `PDL` |
| **Continent / country** | `breadcrumbs.continent`, `primaryDestination` | Where the trip takes place, for place filters. | Europa / Portogallo (`PT`) |

## Flights

| Term | Meaning |
|---|---|
| **Origin** | One of the user's home airports, in priority order (IATA code, e.g. `BLQ`). |
| **Leg** | One direction of travel: *outbound* (origin → arrival airport) or *return* (return airport → origin). |
| **Flight option** | One priced itinerary for a leg, possibly with stops. |
| **Arrival buffer** | The minimum time between landing and the meeting time, for a same-day arrival (default 2 h). |
| **Same day** | The preferred travel day: the start date for the outbound leg, the end date for the return leg. |
| **Shifted day** | The fallback travel day: the day before (outbound) or the day after (return). Used only when the same day has no valid option, or (day before) when the meeting time is unknown. Flagged because it needs an extra night not included in the price. |
| **Score** | How a flight option is ranked: price + value of time × total travel time (default €10/h). Lower is better. |
| **Assumed meeting time** | The meeting time used when the trip does not state one (default 18:00), always flagged with a warning and a way to confirm it. |
| **Estimated total** | Price + Cassa comune + outbound + return. |

## Architecture

| Term | Meaning |
|---|---|
| **Port** | An interface the application defines for something it needs (e.g. `TripCatalog`, `FlightQuotes`). |
| **Adapter** | Code that implements a port with a real technology (WeRoad API, Google Flights, CSV). |
| **Use case** | One thing the application does for its user (`SearchTrips`, `PriceFlights`, `EvaluateTrips`). |
| **Facade** | `TripEvaluator`, the single public entry to all use cases, shared by the CLI, the future API and any future agent. |
| **Criterion** | One selection rule (discount, price, days, period, place); criteria combine with AND. A *departure criterion* judges what the catalogue listing gives; a *trip criterion* needs the trip details (the place). |
| **Verdict** | A criterion's answer about one departure or trip: kept or not, plus the warnings of a kept one. |
| **Unrecognised value** | A value WeRoad sends that this version does not know (a new sales status or age bracket). The departure is kept with a warning, and the run summary counts each such value. |
| **Run warning** | Something the user should know about one departure or trip (an unknown status, a value not found in the text). It travels with the result to the report, instead of being only logged. |
| **Server hint** | The part of a criterion that can be sent to WeRoad's search to download fewer pages. Never trusted for correctness: our criteria always re-check. |
| **Composition root** | `bootstrap`: the one place that chooses the adapters and wires them to the ports. |
