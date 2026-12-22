# Ink Goggles

A [Brave Search Goggle](https://search.brave.com/goggles) that removes AI slop websites and low-quality tech sites, such as Medium, from your search results. It is rebuilt every day.

## Use it

Open the goggle in Brave Search and follow it:

<https://search.brave.com/goggles?goggles_id=https%3A%2F%2Fraw.githubusercontent.com%2FInkedCat%2Fink-goggles%2Fmain%2Fink.goggle>

Raw file: <https://raw.githubusercontent.com/InkedCat/ink-goggles/main/ink.goggle>

## Sources

| List | License |
| --- | --- |
| [AI uBlock Origin Blacklist](https://github.com/alvi-se/ai-ublock-blacklist) | GPL-3.0 |
| [image-search AI Blocklist](https://codeberg.org/just_a_husk/uBlockOrigin-AI-Blocklist), a maintained fork of the [Huge AI Blocklist](https://github.com/laylavish/uBlockOrigin-HUGE-AI-Blocklist) | CC0-1.0 |
| [Bad Website Blocklist](https://github.com/popcar2/BadWebsiteBlocklist), "Low Effort Articles" section only | CC0-1.0 |
| [`platforms.txt`](platforms.txt), tech platforms, tutorial sites and copycats picked for this goggle, partly from [Kagi's most blocked domains](https://kagi.com/stats?stat=insights) | GPL-3.0 |

No listed site is trusted: everything in these lists is discarded, including AI services such as chatbots and image generators. When a list names only part of a site, such as one blog on a shared host, only that part is discarded.

The sites in `platforms.txt` are discarded whole, so good articles hosted there disappear too. Remove a line to keep a site.

To dispute any other entry, report it to the list it comes from.

## How it works

The [workflow](.github/workflows/publish.yml) runs daily at 04:23 UTC, and can be started by hand from the Actions tab. It downloads the lists, builds `ink.goggle` and commits it if anything changed.

If a list is unreachable or suddenly shrinks, the run fails and the previous goggle stays in place. Entries that are not valid hostnames and paths are dropped.

Brave keeps its own copy of the goggle, so every run also resubmits it. That request is undocumented and may stop working. If a run shows a warning, submit the raw file URL at <https://search.brave.com/goggles/create>.

## Development

Python 3.13, no dependencies.

```sh
python -m unittest discover -s tests
python build.py
```

Lists are configured in [`sources.json`](sources.json). `min_entries` is the smallest size accepted for each list.

## License

[GPL-3.0](LICENSE)
