# 0031: Ranker version 3: match between the visitor and the candidate

- Status: accepted
- Date: 2026-12-07

## Problem
Version 2 product features describe a product in general ("do people buy it?"). Version 3 asks whether the
candidate fits this visitor: is it in the same category or brand as what the visitor viewed, and is its price
close to what the visitor looks at? Category (624 ids, one per product), brand (empty in 14.3% of events)
and price come from the table days (decision 0024), like every other feature. Three questions were open.

## Options considered
Compare with what?
1. The last input product only: simplest; the last product matters (cf_last has 10% of the v2 gain) /
   ignores the earlier products.
2. All input products only (shares): the whole picture / loses the latest direction, the same weakness as item-CF.
3. Both: the ranker chooses when to rely on which, like cf_last and cf_score / four features instead of two.

Empty brand:
1. Empty equals empty counts as a match: simple / wrong: two products with unknown brand are not the same brand.
2. If one of the two brands is empty, the feature is empty (NaN): means "we do not know"; LightGBM handles NaN.

Price compared with:
1. The median price of all input products: stable, not moved by one odd product / follows a change of interest slowly.
2. The price of the last input product: follows the latest direction / one odd product (a 10$ case among phones)
   makes every ratio odd.

## Decision
- Option 3 for categories and brands: `same_category_last`, `category_share`, `same_brand_last`, `brand_share`.
- Empty brand: the brand features are NaN when the needed brand is unknown.
- `price_ratio` = candidate price / median price of the input products.

Definitions:
- `same_category_last`: 1 if the candidate has the category of the last input product, else 0.
- `category_share`: share of the known input products that have the candidate's category.
- `same_brand_last`: 1 if same brand as the last input product, 0 if different, NaN if one of the two is unknown.
- `brand_share`: share of the input products with a known brand that have the candidate's brand;
  NaN if the candidate's brand is unknown or no input product has a known brand.
- `price_ratio`: NaN if a price is unknown.

## Why
Using both the last product and all products repeats what worked in version 1. An unknown brand is not a match.
The median price is not moved by one odd product, and the last product is already used by the category
and brand features.

## Consequences
- Input products not in the table days (new products) have no known category, brand or price; they are
  ignored in the shares and the median. If the last product is unknown, the "last" features are NaN.
- Product attributes are taken from the table days, so training and serving use the same rule.
