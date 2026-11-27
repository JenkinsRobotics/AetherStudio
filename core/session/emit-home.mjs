import {readFileSync,writeFileSync,readdirSync,mkdirSync,copyFileSync,existsSync} from 'node:fs';
import {resolve,relative,dirname,extname} from 'node:path';
import {transformSync} from 'esbuild';
const source=resolve(import.meta.dirname,'home'),out=resolve(import.meta.dirname,'dist-home');
function walk(dir){for(const item of readdirSync(dir,{withFileTypes:true})){const path=resolve(dir,item.name);if(item.isDirectory()){walk(path);continue;}if(item.name.includes('.test.'))continue;const dest=resolve(out,relative(source,path));mkdirSync(dirname(dest),{recursive:true});if(['.ts','.tsx'].includes(extname(path))){writeFileSync(dest.replace(/\.tsx?$/,'.js'),transformSync(readFileSync(path,'utf8'),{loader:extname(path)==='.tsx'?'tsx':'ts',jsx:'automatic',format:'esm',target:'es2022'}).code);}else copyFileSync(path,dest);}}
walk(source);
for(const item of readdirSync(out)){if(!item.endsWith('.js'))continue;const path=resolve(out,item);writeFileSync(path,readFileSync(path,'utf8').replace(/(from\s*|import\s*)(["'])(\.\/[^"']+)\2/g,(all,prefix,q,spec)=>existsSync(resolve(out,spec+'.js'))?prefix+q+spec+'.js'+q:all));}
