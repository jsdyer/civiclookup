# Civic Lookup

Find Canadian elected representatives and boundary records using [Represent by Open North](https://represent.opennorth.ca/). Public browser application at **https://coolcode.ca/civiclookup/**. No API account or secret is required.

<!-- coolcode:guide -->
Enter a Canadian postal code or coordinates to see elected representatives and public office contacts. Only a submitted location goes to Open North. If several federal ridings match, compare the Elections Canada maps with your street and choose a riding for House votes. The postal centroid is approximate. Try Halifax or Langley in the separate riding search to see April 2025 turnout, candidate votes and census figures without sharing your location. Open House votes on an MP or riding card. Try Housing, Budget or Bill C-5 to see individual motions and how an MP voted. The opening Ottawa example is a saved lookup. Choose Recent House speeches on a federal card to carry only the public MP identifier into Hansard Lines.
Use **Compare 2021 and 2025 on these boundaries** to see estimated 2021 votes on the 2025 map. Open the 2025 ballot for candidate results or House votes for this riding to choose among its MPs.
Open the [Halifax riding profile](https://coolcode.ca/civiclookup/federal-riding-profiles/halifax/) to compare turnout with Nova Scotia and median age with Dartmouth—Cole Harbour.
<!-- /coolcode:guide -->

## How to use Civic Lookup

Vote Record links carry a public House member ID or a 2025 federal district number with House session 45-1, plus an optional motion search. They exclude the submitted location. Riding results follow the members in the saved House rolls, which can span several officeholders. No election winner is assumed to be the current MP. Federal cards without a verified House profile format offer manual search. Provincial and municipal votes are outside this collection.

Civic Lookup accepts **any syntactically valid Canadian postal code**, or latitude/longitude entered explicitly. Search is not restricted to the city presets. It shows source-reported representative names, offices, districts, assemblies, parties and public office contacts, with official profile/source links. Filter by government level or text, inspect boundary records, and save CSV or a complete JSON lookup receipt. JSON receipts can be reopened locally without sending them to a provider.

The opening Ottawa city-centre result is a dated, real saved example, not a live lookup. A submitted lookup sends only the chosen coordinates or postal code (plus normal connection information) to Open North. There is no automatic geolocation or local search history. Receipts include the location query: review them before sharing.

Postal codes can overlap districts. Available **centroid** and **concordance** matches are combined, deduplicated and labelled. Open North omits representative groups with no matches; these are accepted as empty groups while the original response is preserved in exported receipts. Coordinates narrow the geographic match, but neither method guarantees current officeholders or complete municipal coverage. A retrieval date is not an election date or source-update date. Other boundary records may include historical district versions, school boards and statistical areas; records linked to a returned representative are labelled separately. Confirm contacts and electoral eligibility through the official institution or election authority.

**Expand or customize:** edit `web/config.json`. Change `defaultQuery`, add/remove `presets` (any postal code or coordinates), or tune `pageSize`, `maxPages`, `timeoutMs`, `requestGapMs` and `importMaxBytes`. Presets only fill the form; pressing **Find representatives** submits it. No allowlist of places exists. To replace the saved public example, set `defaultQuery` to a public location and run `python3 scripts/refresh_example.py`, then commit `web/config.json` and `web/data/example.json`. The collector preserves the last-good file on an error and rejects truncated examples. Run the repository's **Browser tool · Check and publish** workflow after committing; main-branch changes build and publish automatically. There is no scheduled collector and no need to rerun it to search a new location.

**How close was the vote?** Search any of 343 federal ridings by name, number, province or candidate without sending a location. Try [Halifax](https://coolcode.ca/civiclookup/#riding=12006) or [Langley Township—Fraser Heights](https://coolcode.ca/civiclookup/#riding=59017). See April 2025 turnout, the margin, all candidates and their shares of valid votes alongside 2021 Census figures. The household income reference year is 2020. Copy a riding link without including your postal code. Location searches show every exact 2023 federal boundary match. When several match, the chooser explains each source and opens just the selected riding. The directory and downloads retain every match. Direct MP links in the chooser require one federal representative with a matching district and House profile. Imported files use district or manual vote search because the supplied profiles are unverified. Follow an MP’s House profile identifier into Vote Record where available. Earlier Ballot History results use a name search and can cover different boundaries.

## Sources, access and limits

- [Official Represent API reference](https://represent.opennorth.ca/api/), checked 2026-11-23: public JSON API, free up to **60 requests/minute**. More queries require contacting Open North. No registration/key is documented for this use.
- [Represent privacy policy](https://represent.opennorth.ca/privacy/): describes provider request/IP logging. The app sets `credentials: omit` and `referrerPolicy: no-referrer`; postal codes and coordinates remain visible to the destination API.
- Actual ordinary HTTPS requests to `/representatives/?point=45.4215,-75.6972&limit=100`, `/boundaries/?contains=45.4215,-75.6972&limit=100`, and `/postcodes/K1A0A6/` returned JSON with `Access-Control-Allow-Origin: *` during development on 2026-11-23. Browser/provider policy can change. Failed lookups leave the prior capture visible with an error, rather than displaying stale results as a new success.
- Data attribution: **Represent by Open North**, together with each record's original public institution link. Boundary sources and reuse terms can differ between sets; follow the linked boundary-set records. This app does not relicense provider data or claim to be an official electoral service.
- One postal lookup uses one request. A coordinate lookup retrieves representatives and boundaries separately and follows pagination. Requests are spaced by at least 1.1 seconds by default. A live capture reaching the page cap is visibly labelled partial; increase `maxPages` within documented bounds if needed. The default saved-example collector rejects partial results.
- The API returns multiple historical boundary sets. We do not infer currentness from a district name or elect a single match arbitrarily. Representative-level labels are based on the reported office (MP, MLA/MPP/MNA/MHA, Mayor/Councillor/Reeve); unfamiliar titles remain **Other**.

## Configuration example

```json
{"label":"Another public place","mode":"coordinates","latitude":49.2827,"longitude":-123.1207}
```

Add that object to `presets`, or use `{"label":"Parliament postal example","mode":"postal","postalCode":"K1A0A6"}`. Existing defaults are approximate public city-centre coordinates, not a user's address. `apiBase` remains the official HTTPS Represent host to keep source provenance and pagination constrained. `examplePath` is a local `./data/name.json` file. Query-specific data comes from the provider, never from a built-in list of representative names.

## Develop and verify

```sh
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
```

The build copies only `web/` into `dist/`; no package install or live API access is needed. Transformations, validation, deduplication, CSV and receipt handling live in `web/model.mjs`; DOM/network behavior in `web/app.mjs`. Rendering uses text nodes, and source links accept HTTP(S) only. Live requests and imported files never cause arbitrary fetches: pagination must remain on the expected Represent endpoint.

CI also runs `tests/browser_smoke.py` in Chromium at a project subpath, checking saved data, custom coordinate and postal lookups, optional representative groups, filtering, exports, import, error preservation and the 390px layout. The postal regression fixture is the actual documentation example at `/postcodes/L5G4L3/`, captured on 2026-11-23, with `representatives_concordance` absent. Browser network tests use deterministic API fixtures; the source checks above are separate real requests. The deployment workflow publishes on successful main-branch builds. GitHub Actions artifacts retain browser screenshots and reviewable site output for seven days; they are not an archive of user searches.

`tool.json` supplies the CoolCode catalogue metadata. `README.md`'s marked guide supplies the longer usage note. `dist/` is generated and must not be committed. This is a static GitHub Pages tool; there is no backend, user account, mail sending, or search-history service.

## Census profiles of federal electoral districts

Look up a riding’s 2021 population, median age and median household income using the 2023 federal electoral boundaries. [Open the collection](https://coolcode.ca/civiclookup/federal-riding-profiles/).

Edit the source URLs and example in `feature.json`. Run `python3 scripts/refresh_feature.py` to rebuild the saved collection, then run the normal project tests and build. Source dates and field definitions appear beside the results.

The checked-in file contains all 343 federal districts for this fixed census edition. Rebuild it when Statistics Canada releases a corrected archive or a new edition. For an offline rebuild, place the official English CSV archive in a directory as `fedcensus.zip` and run `COOLCODE_SOURCE_CACHE=/path/to/directory python3 scripts/refresh_feature.py`. The published archive has SHA-256 `5aaffef13a1edee5a5f4e831b6aba1eaf2f40910cf2901ae4b649b9535c87f70`. The interactive representative lookup continues to query Open North on demand.

## Comparing federal ridings

The offline build joins the two editions by district code for Halifax and Dartmouth—Cole Harbour, and for Abbotsford—South Langley and Langley Township—Fraser Heights. Each page links to the official map, both Census profiles and the matching riding search. Provincial turnout divides the sum of ballots cast by the sum of registered electors. Differences use unrounded rates. Census population includes children, so it is unsuitable as a turnout denominator.

## Federal election results

[Elections Canada’s 45th general election tables 11 and 12](https://www.elections.ca/content.aspx?dir=rep%2Foff%2F45gedata&document=summary&lang=e&section=res) supply the April 28, 2025 vote. Candidate names and affiliations appear in English without incumbency markers. Turnout includes rejected ballots. Candidate shares and percentage-point margins use valid votes. The original Terrebonne tally carries an [annulment notice](https://www.elections.ca/content.aspx?dir=pre&document=feb1326&lang=e&section=med). Later by-elections and party changes do not rewrite these results. Election and census files are separate from exported Open North receipts.

Run `python3 scripts/refresh_election.py` to rebuild this fixed edition after corrections. Optionally pass `--cache DIRECTORY` with the two original CSVs. The collector checks all 343 district codes against the census file, reconciles turnout, ballots, candidates and margins, and stores source URLs and SHA-256 hashes. No scheduled refresh is required. For a future election review the boundary order, exceptional results, source format and expected counts before changing editions.

Federal cards with a valid House profile link also open Hansard Lines with
`#mp=PERSON_ID`. No coordinates, postal code, email or input file is shared.
The recent English debate window can omit a member or a particular intervention.

## Follow a riding without sharing a location

[Halifax](https://coolcode.ca/civiclookup/#riding=12006) opens the same 2025 district in Ballot History’s election results and its 2021 comparison. The earlier name search is separate because boundaries can change. Only one valid district ID opens a shared riding card. Public result links omit postal codes, geographic coordinates and imported records.

The district link to Vote Record is scoped to House session 45-1. The House lists names and provinces, so the receiving tool checks those fields against its 2025 map and includes only recorded participants. It offers a choice when there are multiple members and shows the gap when none match.
