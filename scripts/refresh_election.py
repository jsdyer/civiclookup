"""Rebuild the fixed 2025 federal election edition from Elections Canada tables 11 and 12."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://www.elections.ca/res/rep/off/ovrGE45/62/data_donnees/table_tableau'
PARTIES = [
    'Liberal', 'Conservative', 'NDP-New Democratic Party', 'Parti Rhinocéros Party',
    'Animal Protection Party', 'Green Party', 'Independent', "People\'s Party - PPC",
    'Communist', 'Libertarian', 'Canadian Future Party', 'Marxist-Leninist', 'Centrist',
    'Bloc Québécois', 'No Affiliation', 'Christian Heritage Party',
    'United Party of Canada (UP)', 'Marijuana Party',
]


def rows(raw, headers):
    reader = csv.reader(io.StringIO(raw.decode('utf-8-sig')))
    first = next(reader)
    if any(first[i].split('/')[0].strip() != title for i, title in headers.items()):
        raise ValueError('Unexpected Elections Canada columns')
    return reader


def split_candidate(value):
    english = value.split('/')[0].strip()
    for party in PARTIES:
        if english.endswith(' ' + party):
            name = english[:-len(party)].strip().rstrip('*').strip()
            if name:
                return name, party
    raise ValueError('Unknown candidate format ' + value)


def parse(raw11, raw12, codes):
    districts = {}
    for r in rows(raw11, {2:'Electoral District Number',4:'Electors',6:'Valid Ballots',
                          8:'Rejected Ballots',10:'Total Ballots Cast',11:'Percentage of Voter Turnout'}):
        code = r[2]
        electors, valid, rejected, cast = map(int, (r[4], r[6], r[8], r[10]))
        turnout = float(r[11])
        if (code in districts or min(valid, rejected) < 0 or cast != valid + rejected
                or not 0 < cast <= electors or abs(turnout - 100 * cast / electors) > .051):
            raise ValueError('Invalid totals or duplicate ' + code)
        districts[code] = dict(name=r[1].split('/')[0].replace('--','—'), province=r[0].split('/')[0],
                               electors=electors, valid=valid, rejected=rejected, turnout=turnout, candidates=[])
    if set(districts) != set(codes):
        raise ValueError('Districts differ from the 2023 census geography')
    margins = {}
    for r in rows(raw12, {2:'Electoral District Number',3:'Candidate',6:'Votes Obtained',8:'Majority'}):
        code = r[2]
        name, party = split_candidate(r[3])
        votes = int(r[6])
        if votes < 0:
            raise ValueError('Negative vote count')
        if r[8].strip():
            if code in margins:
                raise ValueError('Multiple winners')
            margins[code] = (name, int(r[8]))
        districts[code]['candidates'].append([name, party, votes])
    for code, district in districts.items():
        people = district['candidates']
        people.sort(key=lambda p: -p[2])
        if (len(people) < 2 or sum(p[2] for p in people) != district['valid']
                or margins.get(code) != (people[0][0], people[0][2]-people[1][2])):
            raise ValueError('Candidate results do not reconcile for ' + code)
    return districts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,help='Read table_tableau11.csv and table_tableau12.csv here')
    cache = parser.parse_args().cache
    sources, tables = [], []
    for number in ('11','12'):
        url = BASE + number + '.csv'
        if cache:
            raw = (cache / url.split('/')[-1]).read_bytes()
        else:
            with urlopen(url,timeout=60) as response:
                raw = response.read()
        sources.append(dict(url=url,sha256=hashlib.sha256(raw).hexdigest()))
        tables.append(raw)
    census = json.loads((ROOT/'web/federal-riding-profiles/records.json').read_text())
    districts = parse(*tables,[r[2] for r in census['rows']])
    if len(districts)!=343 or sum(len(r['candidates']) for r in districts.values())!=1959:
        raise ValueError('Unexpected coverage for this fixed election edition')
    payload = dict(election='2025-04-28', built=datetime.now(timezone.utc).date().isoformat(),
                   sources=sources, districts=districts)
    output = ROOT/'web/data/election-2025.json'
    temp = output.with_suffix('.tmp')
    temp.write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    temp.replace(output)


if __name__=='__main__':
    main()
