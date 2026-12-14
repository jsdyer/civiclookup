import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {matchesFor,findRidings,memberLink,districtMap,districtMember} from '../web/riding-model.mjs';
const base='https://represent.opennorth.ca/boundaries/federal-electoral-districts';
const boundary=id=>({id,url:base+'-2023-representation-order/'+id+'/',matches:['Postal centroid']});
test('keep multiple matches and reject reused or inconsistent codes',()=>{
  const b=boundary('35079');
  const districts={'35079':{},'12006':{},'35075':{}};
  const boundaries=[b,b,boundary('12006'),{...b,id:'35075',url:base+'/35075/'},{...boundary('35075'),id:'35079'}];
  assert.deepEqual([...matchesFor({boundaries,representatives:[]},districts).keys()],['35079','12006']);
});
test('MP boundary can supply an exact match without a boundary list entry',()=>{
  const rep={level:'Federal',boundaryURL:boundary('12006').url,matches:['Coordinate']};
  assert.ok(matchesFor({boundaries:[],representatives:[rep]}, {'12006':{}}).has('12006'));
});
test('search handles accents, punctuation and candidate names',()=>{
  const districts={1:{name:'Québec—Centre',province:'Quebec',candidates:[['Marie Tremblay']]}};
  for(const q of ['quebec centre','Tremblay','1'])assert.equal(findRidings(districts,q).length,1);
});
test('only link a federal House profile ID into Vote Record',()=>{
  const rep={level:'Federal',url:'https://www.ourcommons.ca/Members/en/yasir-naqvi(110572)'};
  assert.equal(memberLink(rep),'https://coolcode.ca/voterecord/#mp=110572');
  assert.equal(memberLink({...rep,level:'Municipal'}),null);
  assert.equal(memberLink({...rep,url:rep.url.replace('ourcommons.ca','example.org')}),null);
});
test('official map links use a known district and its Elections Canada region',()=>{
  const {districts}=JSON.parse(readFileSync(new URL('../web/data/election-2025.json',import.meta.url)));
  for(const id of Object.keys(districts)) {
    const url=new URL(districtMap(id,districts));
    assert.equal(url.origin,'https://www.elections.ca');
    assert.equal(url.searchParams.get('d'),id);
    assert.equal(url.searchParams.get('t'),'/1Dis/'+id);
  }
  assert.equal(districtMap('35064',districts),'https://www.elections.ca/map_02.aspx?d=35064&lang=e&p=06_ON&t=/1Dis/35064');
  assert.match(districtMap('60001',districts),/p=11_YT/);
  assert.equal(districtMap('35999',districts),null);
  assert.equal(districtMap('35064&query=private',districts),null);
});
test('a direct MP link needs one exact federal district match with an official profile',()=>{
  const rep={level:'Federal',name:'Charles Sousa',url:'https://www.ourcommons.ca/Members/en/charles-sousa(114349)',boundaryURL:boundary('35064').url};
  assert.deepEqual(districtMember('35064',[rep]),{name:rep.name,url:'https://coolcode.ca/voterecord/#mp=114349'});
  assert.equal(districtMember('35062',[rep]),null);
  assert.equal(districtMember('35064',[rep,{...rep,name:'Different person'}]),null);
  assert.equal(districtMember('35064',[{...rep,boundaryURL:base+'/35064/'}]),null);
  assert.equal(districtMember('35064',[{...rep,url:'https://example.org/members/en/person(114349)'}]),null);
});
test('a district preserves distinct evidence from both boundaries and representatives',()=>{
  const b=boundary('35064');
  const r={level:'Federal',boundaryURL:b.url,matches:['Postal centroid','Postal concordance']};
  const matches=matchesFor({boundaries:[b],representatives:[r]}, {'35064':{}});
  assert.equal(matches.get('35064').context,'Postal centroid + Postal concordance');
});
