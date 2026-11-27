import type {ApplicationUpdate} from '@aether/ui';
import {AppUpdateArtwork} from './AppUpdateArtwork';
type Feature = Omit<ApplicationUpdate,'artwork'> & {scene: Parameters<typeof AppUpdateArtwork>[0]['scene']};
// Editorial copy lives with the hosted app library, separate from the shared UI widget.
// Evidence: product source + Aether_Map_Lazy_Lighting_Acceptance, Aether_Sketch_Standard.
const features: Record<'studio', Feature[]> = {
 studio:[
  {id:'apps',title:'Your tools, together',description:'Open your enabled Aether applications from one account and workspace.',status:'Available',scene:'library',color:'#a8cbbd'},
  {id:'files',title:'Keep your team organized',description:'Use Drive to browse personal files and shared organization workspaces across apps.',status:'Available',scene:'library',color:'#b7c8e6'},
  {id:'desktop',title:'A home on your desktop',description:'Native desktop packaging is planned, with app-specific local file and engine connections.',status:'Planned',scene:'library',color:'#edc29e'},
 ],

};
export const APP_UPDATES = Object.fromEntries(Object.entries(features).map(([app,items])=>[app,items.map(({scene,...item})=>({...item,artwork:<AppUpdateArtwork scene={scene}/>}))])) as Record<keyof typeof features,ApplicationUpdate[]>;
