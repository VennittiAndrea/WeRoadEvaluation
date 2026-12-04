# Data sources

This document records where each piece of information required by the ADR comes
from, as verified against the live site on 2026-11-29. The architecture and the
plan rely on it. Each source is unofficial and can change without notice, so the
plan treats each one as an assumption that tests guard (recorded fixtures plus a
live smoke test).

> **Status 2026-11-29: WeRoad used under the owner's decision.** WeRoad's terms
> forbid automated collection (§1.4). The owner has decided to set them aside for
> now and revisit the question before the tool is shared (requirements NFR-10.5).

## 1. WeRoad: a public JSON catalogue API

weroad.it is a Nuxt application (Nuxt is a Vue-based web framework). It renders
pages on the server and embeds their data in a `<script id="__NUXT_DATA__">`
block. The same data comes from a JSON API that the site's JavaScript calls. The
site's runtime configuration (`window.__NUXT__.config.public.apiBaseUrl`) names
it as `https://api-catalog.weroad.it`. The endpoints below answered without
authentication and returned `application/json`.

| Endpoint | Returns | Used for |
|---|---|---|
| `POST /tours` with a JSON filter body | All departures ("tours") across the catalogue, 20 per page (11,642 in total on 2026-11-29) | Catalogue scan and server-side pre-filtering |
| `GET /travels/{slug}` | One trip ("travel") in detail, plus its FAQ | Cassa comune, meeting time, place, airports |
| `GET /travels/{slug}/tours/paginated` | The departures of one trip | Departures of a known trip |
| `GET /travels/paginated` | The trip list (553 trips, 28 pages) | Optional trip-level scan |

WeRoad's vocabulary differs from the ADR's. A **travel** is a trip product, such
as "Azzorre Trekking, 8 days". A **tour** is one dated departure of that travel,
with its own price and discount.

### 1.1 Departures (`POST /tours`, `GET /travels/{slug}/tours/paginated`)

Each departure record carries:

| Field | Example | ADR item |
|---|---|---|
| `startingDate`, `endingDate` | `2027-04-02`, `2027-04-09` | Date start and end |
| `price.EUR` | `1709` | Price (after discount) |
| `basePrice.EUR` | `1799` | Price before discount |
| `discountPercentage` | `5` (`null` when there is no discount) | Discount value |
| `discountType.displayName`, `basePriceLabel` | `Black Friday!`, `BLACK FRIDAY` | Promotion name |
| `salesStatus` | `PLANNED`, `CONFIRMED`, `ALMOST_FULL`, `WAITING_LIST` (seen so far) | Bookability (FR-1.2) |
| `ageBadge` | `18-25`, `25-35`, `35-49`, `null` (seen so far) | Age filter (FR-2.9) |
| `coordinator` | `null` for distant departures; otherwise `firstName`, `lastName`, `nickname`, `city`, `social.instagram`… | Contact when the meeting time is unknown (FR-3.6) |
| `travel.slug`, `travel.numberOfDays`, `travel.title` | | Link and days |

On the first page of `POST /tours` (the 20 earliest departures, 2026-11-29), all
20 had a coordinator assigned. Distant departures seen earlier had `null`.
Coordinators are therefore assigned some time before departure. How long before
is not yet measured.

The trip page link is `https://www.weroad.it/viaggi/{travel.slug}`.

**Server-side filters.** The filter body accepts top-level fields. The site's
JavaScript names `dateFrom`, `dateTo`, `priceFrom`, `priceTo`, `durationFrom`,
`durationTo`, `durations`, `discounted`, `discountFrom`, `discountTo`,
`continentId`, `destinationId`, `locationId`, `areaId` and `sort`. Observed
behaviour:

- `{"discounted": true}` reduced the departures from 11,642 to 7,475 and works.
- `{"discountFrom": 20}` returned the same 7,475, including a 4% discount. It does
  **not** apply a threshold the way its name suggests.
- A combination of `discountFrom`, `dateFrom`, `dateTo` and `priceTo` returned 0
  results, so the expected value formats are not yet known.
- A filter nested under `{"filters": {...}}` is ignored.

What the site's own JavaScript shows (read offline on 2026-11-29 from the copy
downloaded earlier; no requests sent):

- For `POST /tours`, the request body is built by a function that copies an
  allow-list of keys from the search state **unchanged**, skipping null, empty
  and empty-array values. The allow-list is `ageRanges, areaId, badgeId,
  coordinatorId, costCenters, currency, dateFrom, dateTo, dateWindow, daysSpan,
  destinationId, discountFrom, discountTo, discountTypeId, discounted,
  durationFrom, durationTo, durations, id, isNoSharingRoomAvailable,
  isWomenOnly, locationId, marketingTags, notifyZeroResults, physicalRating,
  priceFrom, priceTo, slug, sort, status, travelCategories, travelFormats,
  travelId, travelStyles, travelTypes, withUnbookable`.
- The site's destination filter sets `areaId`, `continentId`, `destinationId`
  and `locationId` as **arrays** of IDs, not names. `continentId` is **not** in
  the `/tours` allow-list, so it is either translated into another key first or
  dropped (unknown).
- The site's interface only ever sets `discounted: true|null` for discounts. It
  never sets `discountFrom` or `discountTo`, which explains why `discountFrom`
  had no visible effect.
- `dateFrom` and `dateTo` are passed as the date picker emits them. Their format
  is not visible in this code.
- Responses carry `isRelaxed`. The name suggests the server may loosen a search
  that has no results, which is one more reason not to trust the result set
  (unverified).

**Trust status of each server filter:**

| Filter | Status | Evidence |
|---|---|---|
| `discounted: true` | **Usable as a hint** | Reduces 11,642 → 7,475; the departures returned are discounted |
| `discountFrom` / `discountTo` | **Not trusted** | Accepted but no threshold effect observed; never used by the site's interface |
| `dateFrom` / `dateTo`, `priceFrom` / `priceTo`, `durationFrom` / `durationTo`, `destinationId` | **Unknown** | Value formats not established; the one combined test returned 0 results |
| `continentId` | **Unknown** | Not in the `/tours` allow-list (see above) |

**Consequence for the design (agreed 2026-11-29):** server filters are used only
to reduce the download. Our own criteria (the "data manipulator") always
re-apply every rule. A filter is promoted from "unknown" to "usable as a hint"
only after a test shows that it returns a superset of what our criteria select.
Until then it is not sent. Establishing the unknown formats requires live
requests, which are on hold until the terms question (§1.4) is settled.

### 1.2 Trip detail (`GET /travels/{slug}`)

The response is `{"template", "travel", "faq", "seo"}`. The fields we need:

| Field | Example | ADR item |
|---|---|---|
| `travel.moneyPot.description` (HTML) | `L'importo da versare al coordinatore sarà di circa <strong>210 euro</strong>...` | Cassa comune amount (free text) |
| `travel.moneyPot.list[].description` | `Benzina`, `Whale watching`... | What the cassa comune covers |
| `faq[]` item "Quali sono i dettagli di incontro e partenza per questo viaggio?" | `Il primo giorno ci incontriamo alle <strong>18:00</strong>` | Start (meeting) time |
| `travel.startingPlace`, `travel.endingPlace` | `São Miguel` | Meeting place |
| `travel.airports.outboundArrivalCode` | `PDL` | Destination airport for the outbound flight |
| `travel.airports.inboundDepartureCode` | `PDL` | Departure airport for the return flight |
| `travel.breadcrumbs.continent.name` | `Europa` | Continent filter |
| `travel.primaryDestination` | `{"name": "Portogallo", "isoCodeAlpha2": "PT"}` | Country filter |
| `travel.numberOfDays` | `8` | Days |

Two fields are **free text, not numbers**, and need parsing with explicit failure
handling:

- **Cassa comune:** the amount is a sentence ("circa 210 euro"). The per-day
  "Cassa comune: benzina e parcheggi" boxes in the itinerary list what the fund
  covers, not how much it is.
- **Meeting time:** the itinerary's day 1 links ("ecco qui come funziona il
  ritrovo!") to the FAQ entry above, and the time appears there in prose. The
  same entry also says when the trip ends. In the sample, "L'ultimo giorno sei
  libero di partire in qualsiasi momento" means you are free to leave at any
  time on the last day, which matters for the return flight.

**Meeting-time statistics** (357 of the 553 trips, downloaded on 2026-11-29; the
FAQ item was found in all 357):

| Measure | Value |
|---|---|
| Trips stating a time | 356 of 357 (99.7%) |
| Median | 18:00 |
| Exactly 18:00 | 243 (68%) |
| At 17:00 or later | 298 (83.7%) |
| 12:00-16:59 | 55 (15.4%) |
| Before 12:00 | 3 (0.8%), the earliest 06:00 (Raja Ampat) |
| Median per continent | 18:00 on every continent |

The one trip without an `HH:MM` time says "entro le ore 16" (by 16:00), so the
parser must accept `ore HH`. These figures set the default
`flights.assumed_meeting_time: "18:00"` (requirements FR-4.4.1).

**Contacts.** The trip FAQs give `hello@weroad.it` for itinerary questions ("Puoi
contattarci a hello@weroad.it per richiedere l'itinerario…") and
`booking@weroad.it` for booking changes. Questions about the meeting time go to
`hello@`.

### 1.3 Out of reach

`GET /tours/{tourId}/flights/airports` exists (WeRoad's own flight suggestions)
but returns `401 Unauthorized` without a logged-in user. It is not used.

### 1.4 Rules of use (assessment under NFR-10, checked 2026-11-29)

**robots.txt** (`https://www.weroad.it/robots.txt`) allows `/`. It disallows only
the `custom-page-search` query and `/usdl/`, and it declares
`Content-Signal: ai-train=no, search=yes, ai-input=yes`.

**Terms of use** ("Termini e Condizioni di Utilizzo dei Servizi WeRoad",
<https://www.weroad.it/legal/pacchetto-turistico-scheda-tecnica-weroad>). Among
the prohibited uses:

> L'utilizzo di robot, spider, crawler o altri strumenti automatizzati per
> accedere o raccogliere contenuti del Sito è vietato, salvo che l'accesso
> avvenga per finalità di indicizzazione da parte di motori di ricerca o answer
> engine, o di recupero di singole pagine su richiesta diretta di un utente, da
> parte di agent identificabili tramite user agent documentato, e nel rispetto
> delle istruzioni pubblicate sulla policy tecnica
> https://www.weroad.it/robots.txt, come aggiornate di volta in volta. […]
> Resta invece consentito l'utilizzo dei contenuti per la generazione di
> risposte in tempo reale con citazione della fonte, nei termini indicati dalla
> policy tecnica.

In English: robots, spiders, crawlers and other automated tools may not access
or collect the site's content. There are two exceptions: indexing by search or
answer engines, and **fetching single pages at a user's direct request**, by
agents identifiable through a documented user agent and respecting robots.txt.
The same terms also forbid copying, storing ("conservare") or creating derived
works from the content, and the licence they grant is personal and
non-commercial.

**Assessment: the design as first planned is NOT allowed.** It scans the whole
catalogue (hundreds of requests), caches content on disk and uses a
browser-like user agent. That is automated collection beyond the single-page
exception. On 2026-11-29 the exploration for this plan had already fetched
several hundred trip details before this clause was read. The download was then
stopped, and no further requests are sent to WeRoad until Q11 is decided.

**Options (Q11 in requirements.md):**

| Option | How it works | Fit with the terms | Cost to the project |
|---|---|---|---|
| **A. Ask WeRoad for permission** | Write to WeRoad describing the tool (personal, non-commercial, low rate, documented user agent) and ask for written consent, or for a data feed or affiliate access | Fully compliant if granted | No code change; waiting time; may be refused |
| **B. User-driven single pages** | The tool fetches only what the user asks for in that run (e.g. a list of trip links taken from weroad.it/offerte), one trip at a time, with a documented user agent, no persistent cache of WeRoad content, honouring robots.txt | Matches the letter of the single-page exception, by our reading (not legal advice) | The catalogue-wide discount scan disappears: the user picks the candidate trips on the website, and the tool evaluates them (departures, Cassa comune, meeting time, flights) |
| **C. Manual input** | The user saves pages or copies data; the tool never contacts WeRoad | Compliant on access; personal use of copied content remains a grey area | Much manual work |
| **D. Proceed as designed** | Full catalogue scan | **Violates the terms** | — |

**Owner's decision (2026-11-29):** WeRoad's terms are set aside for now (in
effect option D), to be revisited before the tool is shared or published. The
owner has also written to WeRoad to ask for permission (option A); the answer is
pending. The trip details downloaded during exploration (357 trips) are kept
locally, git-ignored, under `data/weroad/travels/` for analysis. The
conditions the tool keeps meanwhile are in requirements NFR-10.5 (low rate,
persistent cache to avoid repeated requests, trusted pre-filters, honest user
agent) and FR-5.6 (a notice that the data is unofficial and indicative and that
bookings are made on weroad.it). The notice limits misunderstandings. It does not
make the access compliant, and options A-C remain the ways to become so.

## 2. Flight prices

### 2.1 Options

| Option | Nature | Data | Terms (NFR-10) |
|---|---|---|---|
| **Our own Google Flights scraper** | Browser automation (Playwright) or HTTP against google.com/travel/flights | Live | Same problems as fast-flights below, plus all the maintenance on us |
| [fast-flights](https://github.com/AWeirdDev/flights) 3.1.0, MIT licence | Free library: builds Google Flights' protobuf `tfs` parameter and parses the HTML of `https://www.google.com/travel/flights?tfs=…` (`fast_flights/fetcher.py`) | Live | **Grey.** Google's robots.txt disallows `/travel/flights/search`, `/travel/flights/s/` and `/travel/flights/booking`, but not the path fast-flights requests. Google's terms forbid automated access that violates robots.txt. However, fast-flights uses the `primp` client with `impersonate="chrome_145", impersonate_os="macos"` (`fetcher.py:73-74`), i.e. it disguises itself as a human's Chrome browser, which conflicts with NFR-10.3. Google can block it at any time |
| SerpApi `google_flights` | Paid API that returns Google Flights results as JSON. SerpApi does the scraping and is the party bound to Google | Live | Allowed by SerpApi's own terms for its customers (to be read before use). 250 free searches a month; a round trip counts as 2 |
| [Travelpayouts / Aviasales Data API](https://support.travelpayouts.com/hc/en-us/articles/203956163-Aviasales-Data-API) | Official API, free with a token from the Travelpayouts affiliate programme | **Cached**: the cheapest prices found by Aviasales users in the last 48 h (up to 7 days per other sources), not a live search | Official API: allowed under its affiliate terms (to be read). Coverage of small routes (e.g. Bologna → Ponta Delgada) unknown |
| Duffel | Official booking API with live airline offers (NDC) | Live, bookable | Official API; self-serve sign-up, identity checks to go live; charged per booked order |
| Amadeus Self-Service | | | Shut down on 2026-07-17 |
| Kiwi Tequila, Skyscanner | | | Approved partners only |

### 2.2 Build our own, or rely on a pre-built service?

**Rely on a pre-built service, behind our own `FlightProvider` port.** Writing
our own Google Flights scraper would only duplicate fast-flights. It would
inherit the same weak points: an undocumented format that Google changes
without notice, the need to pass as a browser, and the grey area of Google's
terms. And it would put the whole maintenance burden on us. The part worth
building ourselves is the part no service offers, and it is already in the
plan: the policy that chooses flights against the meeting time, the
origin-airport fallback, de-duplication and caching. The port lets us change
provider without touching it.

**Which service (Q12).** The owner wants a **free** source and would build one if
that is more efficient (2026-11-29). Paid or quota-limited sources (SerpApi
beyond 250 searches a month, Duffel) are therefore out. Among the free ones, the
deciding factor is what FR-4.4 and FR-4.6 need: **exact departure and arrival
times and durations** for a specific date, to check the arrival against the
meeting time and to score price plus duration. A cheapest-price-per-day figure
is not enough.

**Decision (owner, 2026-11-29):** fast-flights is the primary provider, with
the NFR-10.3 exception recorded. SerpApi is the secondary provider, used within
its free tier (250 searches a month) when fast-flights fails or for spot checks.
Travelpayouts stays a documented alternative. The reasoning that led there:

1. **fast-flights as the primary provider.** It is free and live, and
   it returns times, durations, stops and carriers for an exact date and route.
   It is MIT-licensed, so if it breaks or is abandoned we can fork it into the
   `flight-search` package. That is the "build our own" path, starting from
   working code instead of from zero. Writing our own client today would
   re-implement the same `tfs` encoding and parsing for no gain. Using it requires
   your explicit OK on the NFR-10.3 exception (browser impersonation) and the
   grey area of Google's terms.
2. **SerpApi as the secondary provider, within its free tier.** It returns
   Google Flights results as JSON, and SerpApi does the scraping and carries
   the terms towards Google. 250 free searches a month (a round trip counts
   as 2) are enough for a fallback when fast-flights fails and for spot checks
   of its prices. Travelpayouts stays a documented alternative: official and
   free, but its prices are cached rather than live, and whether its responses
   include exact times (needed for the meeting-time check) is to be measured.
3. **Our own client only if** both turn out unusable on our routes in the step 6
   spike.

The vendor details above (quotas, cache age, prices) come from vendor
documentation and third-party articles found by search. They have not been
checked on the vendors' own pages, which step 6 must do before choosing.
