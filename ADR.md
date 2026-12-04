# Goal
Analyze weroad trips offering with real prices, best dates and also flight prices.

Reference website: weroad italy.

## Explanation
I want to create a website to handle weroad trips offer. The output should be a table showing info.
There are multiple steps:
- Scrape on weroad
- Get location, number of days, dates and price
- Get related flight prices 
- Present them

We need to scrape weroad website according to different approaches:
- discounts: check which are the trips with more than a certain disocunt percentage. -> We start from here to implement even if we architect to handle also the others options.
- target price: check which trips are within a refence price
- target days: check which trips are within or exactly (distinguish by argument) a target days number
- target period: check which trips are in a certain period (set start and end day)
- target place: check which are the trips related to a certain country or continent (distinguished by argument)
- those can be combined

For the selected trips, check also the info about "Cassa comune" in terms of the amount of money to add for it. This is a field ammounting in the final total price.

For the selected trips, check the reference time at which we are expected to be at the place. You can find it in the toggle info for the first day of the trip under "ecco qui come funziona il ritrovo!".  This will be necessary then to understand at which time to consider the departure flight.

We need then to add the records to a document (csv) defining:
- Link to the weroad trip web page
- Place
- Date start and end
- Price
- Discount value (if present)
- Cassa comune value
- Start time

We need then to evalute the flight prices. We get on google flights and we search from defined points to the destination place. The use must be able to define a list of start airports, the first is the one with higher priority in the search. Check the other start airports option in case there is no flight to the destination. The user can select to check prices for the first N options and add them to the report. We need also to check the way back. Default is to analyze just the first option and to check the second just in case there is no connection in between. I think there are services online to get the best time and money from point A to point B as airports, we will check for them later.

We need then to add the flight time and price to the document. There could be multiple options as can be understood from the previous point. We should add, if available, the link to the registration point for the flights.

For now, we create a csv file. So, the options are provided by configurations yaml files. In the future, we will add a front end. So, structure already the project to have connections to API to frontend easy to integrate. So keep in mind we are building the backend, and there will be a frontend in the future.

## Vocabulary
WeRoad's vocabulary differs from ours:
- a **travel** (WeRoad) is what we call a **trip**: a trip product, such as "Azzorre Trekking, 8 days";
- a **tour** (WeRoad) is what we call a **departure**: one dated occurrence of that trip, with its own price and discount.

All terms used in the project are in [docs/structure/legend.md](docs/structure/legend.md).

## Future steps
- **Entry requirements.** For each selected trip, state whether a traveller of a given nationality (configurable) needs an entry permit or visa for the destination country, and add it to the trip info in the report.

## Technical info
Remeber that we have skill to write high quality standard code.  We follow TDD rules too. I want a modular, clean, strong architecture. We build now to facilitate our future and make a great software.

### Agentic AI
For now, we don't want AI agents. The architecture must be able to handle adding them later.
