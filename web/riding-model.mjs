// Older and unversioned federal sets can reuse codes for different places.
export function ridingCode(url) {
  return /^https:\/\/represent\.opennorth\.ca\/boundaries\/federal-electoral-districts-2023-representation-order\/(\d{5})\/?$/.exec(url)?.[1];
}
export function matchesFor({boundaries,representatives},districts) {
  const matches=new Map();
  function add(code,methods,fromRep) {
    if(!code||!Object.hasOwn(districts,code))return;
    if(!matches.has(code))matches.set(code,{fromRep,methods:new Set()});
    for(const method of methods)matches.get(code).methods.add(method);
  }
  for(const b of boundaries) {
    const code=ridingCode(b.url);
    if(!b.id || b.id===code)add(code,b.matches,false);
  }
  for(const r of representatives) {
    if(r.level==='Federal')add(ridingCode(r.boundaryURL),r.matches,true);
  }
  for(const match of matches.values())match.context=(match.fromRep?'Representative district · ':'')+[...match.methods].join(' + ');
  return matches;
}
// Elections Canada's 2023 map index uses a separate province numbering scheme.
const mapRegions={
  10:'01_NL',11:'02_PE',12:'03_NS',13:'04_NB',24:'05_QC',35:'06_ON',
  46:'07_MB',47:'08_SK',48:'09_AB',59:'10_BC',60:'11_YT',61:'12_NT',62:'13_NU'
};
export function districtMap(id,districts) {
  if(typeof id!=='string'||!/^\d{5}$/.test(id)||!Object.hasOwn(districts,id))return null;
  const region=mapRegions[id.slice(0,2)];
  return region?'https://www.elections.ca/map_02.aspx?d='+id+'&lang=e&p='+region+'&t=/1Dis/'+id:null;
}
export function districtMember(id,representatives) {
  const reps=representatives.filter(rep=>rep.level==='Federal'&&ridingCode(rep.boundaryURL)===id);
  if(reps.length!==1)return null;
  const url=memberLink(reps[0]);
  return url?{name:reps[0].name,url}:null;
}
const fold=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
export function findRidings(districts,query) {
  const term=fold(query), words=term.split(' ');
  const result=Object.entries(districts).filter(([id,d])=>{
    const hay=fold([id,d.name,d.province,...d.candidates.map(c=>c[0])].join(' '));
    return words.every(w=>hay.includes(w));
  });
  return result.sort(([,a],[,b])=>Number(fold(b.name)===term)-Number(fold(a.name)===term)||a.name.localeCompare(b.name,'en-CA'));
}
export function memberLink(rep) {
  if(rep.level!=='Federal')return null;
  const id=/^https:\/\/(?:www\.)?ourcommons\.ca\/members\/(?:en|fr)\/[^/?#]*\((\d+)\)\/?(?:[?#].*)?$/i.exec(rep.url)?.[1];
  return id?'https://coolcode.ca/voterecord/#mp='+id:null;
}
