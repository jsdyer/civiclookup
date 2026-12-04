// Older and unversioned federal sets can reuse codes for different places.
export function ridingCode(url) {
  return /^https:\/\/represent\.opennorth\.ca\/boundaries\/federal-electoral-districts-2023-representation-order\/(\d{5})\/?$/.exec(url)?.[1];
}
export function matchesFor({boundaries,representatives},districts) {
  const matches=new Map();
  for(const b of boundaries) {
    const code=ridingCode(b.url);
    if(code && (!b.id || b.id===code) && Object.hasOwn(districts,code)) matches.set(code,b.matches.join(' + '));
  }
  for(const r of representatives) {
    const code=ridingCode(r.boundaryURL);
    if(r.level==='Federal' && code && Object.hasOwn(districts,code) && !matches.has(code))
      matches.set(code,'Representative district · '+r.matches.join(' + '));
  }
  return matches;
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
