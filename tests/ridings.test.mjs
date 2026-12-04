import test from 'node:test';
import assert from 'node:assert/strict';
import {matchesFor,findRidings,memberLink} from '../web/riding-model.mjs';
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
