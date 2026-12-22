# Data and sources

## Initial research dataset

Compiled on 22 December 2026: 20 Indian consumer companies, 8 trends, 27 signals and 3 full theses. The files are in `scout/seed_data/`, so every claim can be reviewed or corrected in a pull request.

The companies include early-stage targets and larger businesses kept as comparisons. Interpretations, scores and theses were drafted with AI assistance.

## Evidence labels

| Label | Meaning |
|---|---|
| Verified fact | Traceable to a filing or official statistic, as reported by the linked source |
| Source-supported observation | Stated by a named source, company or survey; not independently confirmed |
| Analytical interpretation | Reasoning or arithmetic applied to the evidence |
| User-entered assumption | An input or belief; not evidence |
| Unknown / requires validation | Not available from the sources reviewed |

Each source also records how it was read: article text, public RSS entry, company directory page or search summary only. Open the original before relying on anything marked as a search summary.

Missing information is shown as unavailable. Company websites were taken from directory pages and not opened one by one. No website is listed for FirstClub because none was confirmed.

## Live signals

The app reads the public RSS feeds of Entrackr, Inc42 and YourStory when you choose **Refresh public feeds**, and through the scheduled workflow.

- robots.txt is read first and respected.
- Only the headline, a short excerpt, the date and the link are stored.
- No page scraping, logins, paywalled text or LinkedIn data.
- Simple keyword rules set the category and relevance, so expect some mistakes. Dismiss or edit items in Opportunity Radar.

To add a source, write a class with a `name` and a `fetch()` method that returns `RawSignal` items, and pass it to `ingest()`. For another RSS feed, add an entry to `FEEDS` in `scout/ingestion.py`. Check the publisher's terms first.

## Your own data

Anything you add stays in your SQLite file. When you run an AI function, the records it needs are sent to the Claude API. Do not store confidential deal information in a public deployment.
