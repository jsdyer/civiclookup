import {matchesFor,findRidings,ridingCode,districtMap,districtMember} from './riding-model.mjs?v=districts-1';
const $=id=>document.getElementById(id);
const number=n=>Number(n).toLocaleString('en-CA');
const percent=n=>n.toFixed(1)+'%';
const share=(votes,valid)=>100*votes/valid;
const source='https://www.elections.ca/content.aspx?dir=rep%2Foff%2F45gedata&document=summary&lang=e&section=res';
function el(tag,text,cls) {
  const n=document.createElement(tag);
  if(text!=null)n.textContent=text;
  if(cls)n.className=cls;
  return n;
}
function link(text,url) {
  const a=el('a',text);a.href=url;a.referrerPolicy='no-referrer';return a;
}
export function houseVotes(url,person) {
  const block=el('div',null,'house-votes');
  const main=link(person?'How this MP voted':'House votes for this riding',url);
  main.className='house-main';
  block.append(main);
  if(person && /^#mp=\d+$/.test(new URL(url).hash)){
    block.append(link('Recent House speeches','https://coolcode.ca/hansardlines/'+new URL(url).hash));
  }
  for(const topic of ['Housing','Budget','C-5']) {
    const a=link(topic==='C-5'?'Bill C-5':topic,url+'&q='+encodeURIComponent(topic));
    a.setAttribute('aria-label',a.textContent+' votes in Vote Record');
    block.append(a);
  }
  block.append(el('small',person
    ? 'Read each motion and see how the MP voted on it. Topic links search the words in the recorded questions.'
    : 'Follow MPs who appear for this riding in recorded House decisions. The seat may have changed hands. Some MPs have no recorded votes.'));
  return block;
}
const localURL=id=>'#riding='+id;
const load=async path=>{
  const response=await fetch(path);
  if(!response.ok)throw Error('Missing local file');
  return response.json();
};
let districts, profiles, capture, onMultiple, allowMember;
function mapLink(id) {
  const a=link('Elections Canada map ↗',districtMap(id,districts));
  a.target='_blank';a.rel='noopener noreferrer';
  a.setAttribute('aria-label','Elections Canada map for '+districts[id].name+' (new tab)');
  return a;
}
function profile(id) {
  const row=profiles?.get(id);
  const p=el('p',null,'census-strip');
  if(!row) {
    p.append('Census details unavailable. ',link('Browse riding profiles','./federal-riding-profiles/'));
    return p;
  }
  p.append(el('strong','2021 Census '),' · '+number(row[3])+' people (rounded) · Median age '+row[4]+' · Median household income $'+number(row[5])+' in 2020. ',link('Statistics Canada',row[6]));
  const comparison=$('profile-'+id);
  if(comparison)p.append(' · ',link('Compare turnout and census figures',comparison.href));
  return p;
}
function card(id,context,open,member=null) {
  const d=districts[id], [first,next]=d.candidates;
  const gap=first[2]-next[2], annulled=id==='24073';
  const box=el('article',null,'riding-card');
  box.append(el('p',context+' · '+d.province+' · District '+id,'riding-label'),el('h3',d.name));
  if(annulled) {
    const warning=el('p','The Supreme Court annulled this result on February 13, 2026. These are the original vote counts. ');
    warning.append(link('Elections Canada notice','https://www.elections.ca/content.aspx?dir=pre&document=feb1326&lang=e&section=med'));
    box.append(warning);
  }
  const headline=el('p');
  headline.append('April 28, 2025 · ',el('strong',first[0]),' ('+first[1]+') led '+next[0]+' by ',
    el('strong',number(gap)+(gap===1?' vote':' votes')),'. Turnout was ',el('strong',percent(d.turnout)),'.');
  const details=el('details');details.open=open;
  details.append(el('summary','See all '+d.candidates.length+' candidates, votes and turnout'));
  const list=el('ol',null,'vote-list');
  for(const [name,party,votes] of d.candidates) {
    const item=el('li'),pct=share(votes,d.valid),track=el('div',null,'vote-track'),fill=el('div');
    track.setAttribute('aria-hidden','true');fill.style.width=pct+'%';track.append(fill);
    const line=el('div',null,'vote-line'),label=el('span');
    label.append(el('strong',name),' · '+party);
    line.append(label,el('span',number(votes)+' · '+percent(pct)));
    item.append(line,track);list.append(item);
  }
  details.append(list,el('p','Bars show each candidate’s share of '+number(d.valid)+' valid votes. The lead was '+Number(share(gap,d.valid).toFixed(3))+' percentage points.'),
    el('p',number(d.valid+d.rejected)+' ballots cast, including '+number(d.rejected)+' rejected, out of '+number(d.electors)+' registered electors. Later by-elections and changes of party are outside this snapshot.'));
  const links=el('p',null,'riding-links');
  if(!open)links.append(link('Open riding link',localURL(id)),' · ');
  links.append(mapLink(id),' · ',link('Elections Canada tables 11 and 12',source),' · ',
    link('Open the 2025 ballot','https://coolcode.ca/ballothistory/?group=Federal+2025&q=fed-2025-'+id+'#rows'),' · ',
    link('Compare 2021 and 2025 on these boundaries','https://coolcode.ca/ballothistory/boundaries/?id='+id),
    ' (2021 votes are estimates on the 2025 map).');
  const history=link('Search earlier elections by riding name','https://coolcode.ca/ballothistory/?'+new URLSearchParams({scope:'all',q:'Federal '+d.name.replace(/—/g,' '),facet:d.province}));
  details.append(history,el('p','Earlier elections used different boundaries. New or renamed ridings may have no older matches.'));
  const copy=el('button','Copy riding link');
  copy.type='button';
  copy.onclick=async()=>{
    const url=new URL(location.pathname+localURL(id),location.origin).href;
    try {await navigator.clipboard.writeText(url);copy.textContent='Riding link copied';}
    catch {const input=el('input');input.value=url;input.readOnly=true;input.setAttribute('aria-label','Copy this riding link');copy.replaceWith(input);input.select();}
  };
  links.append(' ',copy);
  const votes='https://coolcode.ca/voterecord/#'+new URLSearchParams({district:id,session:'45-1'});
  if(member) {
    const mp=el('p','MP in this capture · ');
    mp.append(el('strong',member.name));
    box.append(mp,houseVotes(member.url,true));
    links.prepend(link('House votes for this riding',votes),' · ');
  }
  box.append(headline);
  if(!member)box.append(houseVotes(votes,false));
  box.append(details,profile(id),links);
  return box;
}
function chooser(matches) {
  const panel=el('div',null,'riding-chooser');
  const intro=el('p','Check your street on the official maps, then choose one riding for votes and election results. Links leave out your postal code and coordinates. ');
  intro.append(link('Search by name instead','#browse-ridings'));
  const list=el('ul'), result=el('div');
  result.id='selected-riding';
  panel.append(el('h3','Which federal riding covers your address?'),intro,list,result);
  for(const [id,{context,methods}] of matches) {
    const d=districts[id], item=el('li'), label=el('div');
    label.append(el('strong',d.name),' · '+d.province+' · District '+id);
    if(methods.has('Postal centroid'))label.append(el('p','Postal centroid · The approximate centre of the postal code falls here.'));
    if(methods.has('Postal concordance'))label.append(el('p','Postal concordance · The directory lists this riding for the postal code.'));
    if(methods.has('Coordinate match'))label.append(el('p','The directory returned this riding for the submitted point.'));
    const choose=el('button','Choose riding');
    choose.type='button';
    choose.setAttribute('aria-label','Choose riding · '+d.name);
    choose.setAttribute('aria-pressed','false');
    choose.setAttribute('aria-controls',result.id);
    choose.onclick=()=>{
      for(const button of list.querySelectorAll('button'))button.setAttribute('aria-pressed',String(button===choose));
      const selected=card(id,'Your selection · '+context,false,allowMember?districtMember(id,capture.representatives):null);
      result.replaceChildren(selected);
      const heading=selected.querySelector('h3');
      heading.tabIndex=-1;heading.focus();
      selected.scrollIntoView({block:'start'});
    };
    item.append(label,mapLink(id),choose);
    list.append(item);
  }
  return panel;
}
function renderMatches() {
  if(!districts||!capture)return;
  const target=$('matched-ridings'), matches=matchesFor(capture,districts);
  target.replaceChildren();
  if(!matches.size) {
    target.append('No exact 2023 federal district code in this capture. ',link('Find a riding by name','#browse-ridings'));
    return;
  }
  if(matches.size>1) {
    target.append(chooser(matches));
    onMultiple();
    return;
  }
  for(const [id,{context}] of matches)target.append(card(id,context,false));
}
export function showRidings(normalized,requireChoice,trustProfiles) {
  // Keep a shared riding open during initialization. A new lookup takes precedence.
  if(capture) {
    $('browse-ridings').open=false;
    $('chosen-riding').replaceChildren();
    if(location.hash.startsWith('#riding=')||location.hash==='#browse-ridings')
      history.replaceState(null,'',location.pathname+location.search);
  }
  capture=normalized;onMultiple=requireChoice;allowMember=trustProfiles;renderMatches();
}
export function boundaryLink(boundary) {
  const id=ridingCode(boundary.url);
  return id&&(!boundary.id||boundary.id===id)?link('2025 votes and census',localURL(id)):null;
}
function browse() {
  const input=$('riding-query'), list=$('riding-list');
  const results=findRidings(districts,input.value);
  $('riding-count').textContent=results.length?results.length+' matches. '+(results.length>20?'Showing the first 20. Narrow your search to see more.':'Choose a riding to see the vote.'):'No matches. Try a shorter name or district number.';
  list.replaceChildren(...results.slice(0,20).map(([id,d])=>link(d.name+' · '+d.province,localURL(id))));
}
function follow() {
  if(!districts)return;
  const ids=new URLSearchParams(location.hash.slice(1)).getAll('riding');
  const [id]=ids;
  if(location.hash==='#browse-ridings') {
    $('chosen-riding').replaceChildren();
    $('browse-ridings').open=true;
    $('riding-query').focus();
    return;
  }
  if(!ids.length) {
    $('chosen-riding').replaceChildren();
    return;
  }
  $('browse-ridings').open=true;
  const chosen=$('chosen-riding');
  chosen.replaceChildren(ids.length===1 && /^\d{5}$/.test(id) && Object.hasOwn(districts,id)?card(id,'Riding search · Independent of the location below',true):el('p','Unknown district number. Search by name below.'));
  chosen.focus();chosen.scrollIntoView({block:'start'});
}
window.addEventListener('hashchange',follow);
document.addEventListener('click',event=>{
  const href=event.target.closest('a')?.getAttribute('href');
  if(href&&href===location.hash&&(href.startsWith('#riding=')||href==='#browse-ridings')){event.preventDefault();follow();}
});
$('riding-query').oninput=browse;
Promise.all([load('./data/election-2025.json'),load('./federal-riding-profiles/records.json').catch(()=>null)])
  .then(([votes,census])=>{
    districts=votes.districts;
    profiles=new Map((census?.rows||[]).map(r=>[r[2],r]));
    $('riding-query').disabled=false;
    browse();renderMatches();follow();
  }).catch(()=>{
    for(const id of ['matched-ridings','riding-count'])$(id).replaceChildren('Riding results could not load. ',link('Open Elections Canada',source));
  });
