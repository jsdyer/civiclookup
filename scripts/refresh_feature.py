"""Read 2021 Census characteristics for the 2023 Representation Order only."""
from collections import defaultdict
import csv,io,zipfile
from feature_io import refresh

def collect(get,c):
    values=defaultdict(dict); names={}
    with zipfile.ZipFile(get('fedcensus.zip',c['inputs'][0])) as z:
        path=next(n for n in z.namelist() if n.lower().endswith('_data.csv'))
        with io.TextIOWrapper(z.open(path),encoding='cp1252') as data:
            for r in csv.DictReader(data):
                if r['GEO_LEVEL']!='Federal electoral district (2023 Representation Order)' or r['CHARACTERISTIC_ID'] not in {'8','40','243'}:continue
                code=r['ALT_GEO_CODE'];names[code]=(r['GEO_NAME'],r['DGUID'])
                val=r['C1_COUNT_TOTAL'].strip()
                values[code][r['CHARACTERISTIC_ID']]=val
    rows=[]
    for code,fields in values.items():
        name,dguid=names[code]
        rows.append([name,code[:2],code,fields.get('8',''),fields.get('40',''),fields.get('243',''),'https://www12.statcan.gc.ca/census-recensement/2021/dp-pd/prof/details/page.cfm?Lang=E&DGUIDlist='+dguid])
    return sorted(rows),'2021 Census · 2023 Representation Order · income reference year 2020'
if __name__=='__main__':refresh(collect)
