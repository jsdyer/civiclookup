"""Build the four reviewed comparisons from the fixed local election and census editions."""
from datetime import date
from html import escape
import json
from pathlib import Path
from string import Template

COLLECTION = 'federal-riding-profiles'
PAIRS = [('59001', '59017'), ('12006', '12005')]
REGIONS = {'59': ('British Columbia', '10_BC', 43), '12': ('Nova Scotia', '03_NS', 11)}
SLUGS = {
    '59001': 'abbotsford-south-langley',
    '59017': 'langley-township-fraser-heights',
    '12006': 'halifax',
    '12005': 'dartmouth-cole-harbour',
}


def ballots(d):
    return d['valid'] + d['rejected']


def province_turnout(districts, prefix):
    province, _, count = REGIONS[prefix]
    group = [d for code, d in districts.items() if code.startswith(prefix)]
    if len(group) != count:
        raise ValueError(f'Incomplete province for {province}')
    for d in group:
        votes = [c[2] for c in d['candidates']]
        if (d['province'] != province or d['valid'] <= 0 or d['rejected'] < 0
                or ballots(d) > d['electors'] or round(100 * ballots(d) / d['electors'], 1) != d['turnout']
                or min(votes) < 0 or sum(votes) != d['valid'] or sorted(votes, reverse=True) != votes):
            raise ValueError(f'Check district results for {province}')
    return 100 * sum(map(ballots, group)) / sum(d['electors'] for d in group)


def election_rows(district):
    for rank, (name, party, votes) in enumerate(district['candidates']):
        share = 100 * votes / district['valid']
        elected = ' <span class="elected">Elected</span>' if rank == 0 else ''
        yield (f'<tr><th scope="row">{escape(name)}{elected}<small>{escape(party)}</small></th>'
               f'<td>{votes:,}</td><td><b>{share:.1f}%</b>'
               f'<span class="track" aria-hidden="true"><i style="width:{share:.3f}%"></i></span></td></tr>')


def comparison(code, row, peer):
    """Each pair shares a recognizable place name or region but covers distinct districts."""
    pop = int(row[3]) - int(peer[3])
    age = float(row[4]) - float(peer[4])
    income = int(row[5]) - int(peer[5])
    peer_name = escape(peer[0].replace('--', '—'))
    if code.startswith('59'):
        return (f'Both riding names include Langley. The rounded population counts differ by {abs(pop):,} people. '
                f'Median household income here was ${abs(income):,} {"higher" if income > 0 else "lower"} '
                f'than in {peer_name} in 2020.')
    return (f'Halifax here refers to the federal riding. The median age '
            f'in {escape(row[0].replace("--", "—"))} was {abs(age):.1f} years {"higher" if age > 0 else "lower"} than in {peer_name}. '
            f'The rounded population count here was {abs(pop):,} {"larger" if pop > 0 else "smaller"}.')


def profile(template, code, other, election, census, turnout):
    d = election['districts'][code]
    peer = election['districts'][other]
    rows = census['rows']
    row, comparison_row = rows[code], rows[other]
    first, second = d['candidates'][:2]
    gap = first[2] - second[2]
    difference = 100 * ballots(d) / d['electors'] - turnout
    if gap <= 0:
        raise ValueError(f'Review tied result for {code}')
    province, region, count = REGIONS[code[:2]]
    benchmark = ('level with' if abs(difference) < .05 else
                 f'{abs(difference):.1f} percentage points {"above" if difference > 0 else "below"}')
    return template.substitute(
        name=escape(d['name']), code=code, slug=SLUGS[code], province=province, region=region,
        winner=escape(first[0]), party=escape(first[1]), winner_share=f'{100 * first[2] / d["valid"]:.1f}%',
        runner=escape(second[0]), margin=f'{gap:,}', lead=f'{100 * gap / d["valid"]:.2f}',
        candidates=''.join(election_rows(d)), valid=f'{d["valid"]:,}', rejected=f'{d["rejected"]:,}',
        cast=f'{ballots(d):,}', electors=f'{d["electors"]:,}', turnout=f'{d["turnout"]:.1f}%',
        province_turnout=f'{turnout:.1f}%', benchmark=benchmark, count=count,
        other=escape(peer['name']), other_slug=SLUGS[other], other_code=other,
        population=f'{int(row[3]):,}', age=f'{float(row[4]):.1f}', income=f'{int(row[5]):,}',
        other_population=f'{int(comparison_row[3]):,}', other_age=f'{float(comparison_row[4]):.1f}',
        other_income=f'{int(comparison_row[5]):,}', comparison=comparison(code, row, comparison_row),
        census_url=escape(row[6]), other_url=escape(comparison_row[6]),
        checked=date.fromisoformat(census['checked']), built=date.fromisoformat(election['built']))


def add_links(path, prefix, districts):
    page = path.read_text(encoding='utf-8')
    if page.count('</main>') != 1:
        raise ValueError(f'Missing profile link location in {path}')
    links = ''.join(f'<li><a id="profile-{code}" href="{prefix}{slug}/">{escape(districts[code]["name"])}</a></li>'
                    for code, slug in SLUGS.items())
    block = ('<section><h2>Compare federal ridings</h2>'
             '<p>See the 2025 results, compare turnout with the province and read two local census profiles side by side.</p>'
             f'<ul class="profile-links">{links}</ul></section>')
    path.write_text(page.replace('</main>', block + '</main>'), encoding='utf-8')


def build_profiles(stage):
    directory = stage / COLLECTION
    election = json.loads((stage / 'data/election-2025.json').read_text(encoding='utf-8'))
    census = json.loads((directory / 'records.json').read_text(encoding='utf-8'))
    if (election['election'] != '2025-04-28'
            or census['period'] != '2021 Census · 2023 Representation Order · income reference year 2020'):
        raise ValueError('Review the new election or census edition before building comparisons')
    districts = election['districts']
    rows = {r[2]: r for r in census['rows']}
    if len(rows) != len(census['rows']) or len(rows) != 343 or rows.keys() != districts.keys():
        raise ValueError('Expected 343 matching district codes')
    for code, slug in SLUGS.items():
        row, name = rows[code], districts[code]['name']
        if (row[1] != code[:2] or row[0].replace('--', '—') != name
                or name.lower().replace('—', '-').replace(' ', '-') != slug
                or row[6] != 'https://www12.statcan.gc.ca/census-recensement/2021/dp-pd/prof/details/page.cfm?Lang=E&DGUIDlist=2023A0004' + code
                or int(row[3]) <= 0 or not 0 < float(row[4]) < 120 or int(row[5]) <= 0):
            raise ValueError(f'Check census district {code}')
    census['rows'] = rows
    template = Template(Path(__file__).with_name('riding_profile.html').read_text(encoding='utf-8'))
    for first, second in PAIRS:
        turnout = province_turnout(districts, first[:2])
        for code, peer in ((first, second), (second, first)):
            folder = directory / SLUGS[code]
            folder.mkdir()
            html = profile(template, code, peer, election, census, turnout)
            (folder / 'index.html').write_text(html, encoding='utf-8')
    add_links(stage / 'index.html', f'./{COLLECTION}/', districts)
    add_links(directory / 'index.html', './', districts)
