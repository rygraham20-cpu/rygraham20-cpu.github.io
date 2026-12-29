# Pack Compare

Compare two supplier offers for a single product. The cheapest unit price can lose once whole packs and shipping are included. Students, buyers and small retailers can check this before placing an order.

## Run the tool

Open Pack Compare from the portfolio navigation. A modern browser with JavaScript is enough. To run a local copy, download the repository ZIP, extract it and open a terminal in the repository root. With Python 3 installed, run `python -m http.server 8039 --bind 127.0.0.1` and visit http://127.0.0.1:8039/pack-compare/ on that machine. Stop with Ctrl+C. No account, configuration or network service is required for the local calculation.

1. Enter units needed, then units per pack and price per pack for each supplier.
2. Enter minimum packs (1 for no additional minimum) and flat freight (0 for free). Leave the last field blank unless shipping becomes free at a particular goods subtotal.
3. Read the breakdown and the winner over a range of nearby order sizes. Review excess units before choosing. Use **Restore example** to reset.

### Example

| Input or result | A | B |
| --- | ---: | ---: |
| Units needed | 95 | 95 |
| Pack size | 12 | 20 |
| Pack cost | $21 | $36 |
| Minimum packs | 1 | 4 |
| Freight | $18 | $12 |
| Free shipping threshold | None | $175 |
| Packs purchased | 8 | 5 |
| Excess units | 1 | 5 |
| Delivered total | $186 | $180 |

B saves $6. Try 80 units with $40 freight for B. Buying five packs from B costs $180, less than the $184 for its four-pack minimum with freight. A still wins overall at that quantity.

## Design and limits

The HTML form calls app.js, which validates values through cost.js and renders plain text. Quantities, sizes and minimums range from 1 to 100,000. Money is nonnegative USD up to $9,999,999.99, using integer cents. There are no external libraries, uploads, analytics or application storage. Browser extensions, history or form recovery may have their own behavior.

Each quote uses the fewest packs that satisfy demand and the minimum. Below the free freight threshold, ordering additional packs cannot reduce goods cost. The first pack count reaching the threshold is therefore the only other candidate needed. If delivered totals tie, the smaller order wins within that supplier. When suppliers tie, both are shown. The demand view groups adjacent equal winners within 20 units either side, clipped to the allowed range.

No inventory capacity, lead times, rebates, tax or spoilage costs are modeled. Large leftover quantities can make the cheapest cash outlay impractical. Future work could add a storage limit with an explicit infeasible state.

## Contribute

Run `node tests/quotes.test.js` from the repository root with Node 22 or later. Tests include 12,600 comparisons to an exhaustive search. For a change, add a case using fictional prices, explain the assumptions and test keyboard use, narrow screens, invalid values and reset. Do not post vendor data. Developed with AI assistance. [MIT license](../LICENSE).
