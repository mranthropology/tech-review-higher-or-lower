# Tech Review Higher or Lower

A streak-based guessing game. Two products from published tech reviews: the left one shows its score, the right one hides it. Guess whether the right one scored higher or lower. Pros and cons are shown as clues, and every card links back to the full review.

Play: open `index.html` (works from `file://`, or host the folder anywhere static, e.g. GitHub Pages).

## Data
- `scraper.py` walks The Verge's public monthly sitemaps, picks `-review` URLs, and reads the scored product blocks (name, score, pros, cons) from each page. One request at a time, 0.8s delay, local cache in `data/cache/`, stops on 403/429.
- Year is the year the **review was published** (The Verge doesn't expose a release date).
- `build.py` writes `data/reviews.js` (only products with pros or cons) for the game.

```
python3 scraper.py --since-year 2018
python3 build.py
```

No images are collected or shown. Scores, pros and cons are The Verge's; this is an unofficial fan project.
