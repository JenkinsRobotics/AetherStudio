import {expect, test} from 'vitest';
import {organizationChildren} from './workspace-root';
const workspaces = [
  {id:'root',organization:'org',name:'Jenkins Robotics',role:'owner',is_default:true},
  {id:'eng',organization:'org',name:'Engineering',role:'owner'},
  {id:'same',organization:'org',name:'Jenkins Robotics',role:'owner'},
  {id:'other',organization:'elsewhere',name:'Admin',role:'owner'},
];
test('company directory includes its accessible default and named workspaces without conflating same names',()=>{
  expect(organizationChildren(workspaces,'org').map(w=>w.id)).toEqual(['root','eng','same']);
  expect(organizationChildren(workspaces,'elsewhere').map(w=>w.id)).toEqual(['other']);
  expect(organizationChildren(workspaces,'missing')).toEqual([]);
  expect(organizationChildren(workspaces.filter(w=>w.id!=='root'),'org').map(w=>w.id)).toEqual(['eng','same']);
});
