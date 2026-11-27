// Ship JavaScript and declarations, so Node consumers (test runners, scripts) need no TypeScript loader.
import { readFileSync, writeFileSync, mkdirSync, readdirSync, copyFileSync, existsSync } from 'node:fs';
import { resolve, dirname, relative, extname } from 'node:path';
import { execFileSync } from 'node:child_process';
import { transformSync } from 'esbuild';
const root=process.cwd(), source=resolve(root,'src'), target=resolve(root,'dist-lib');
const config={compilerOptions:{target:'ES2022',lib:['ES2022','DOM','DOM.Iterable'],module:'ESNext',moduleResolution:'bundler',strict:true,skipLibCheck:true,declaration:true,emitDeclarationOnly:true,outDir:'dist-lib',rootDir:'src'},include:['src'],exclude:['src/**/*.test.*']};
writeFileSync('tsconfig.package.json',JSON.stringify(config,null,2)+'\n');
execFileSync(process.execPath,['node_modules/typescript/bin/tsc','-p','tsconfig.package.json'],{stdio:'inherit'});
function walk(dir){for(const item of readdirSync(dir,{withFileTypes:true})){const path=resolve(dir,item.name);if(item.isDirectory()){walk(path);continue;}if(item.name.includes('.test.')||item.name.endsWith('.d.ts'))continue;const dest=resolve(target,relative(source,path));mkdirSync(dirname(dest),{recursive:true});if(['.ts','.tsx'].includes(extname(path))){const result=transformSync(readFileSync(path,'utf8'),{loader:'ts',format:'esm',target:'es2022',sourcefile:relative(source,path)});writeFileSync(dest.replace(/\.tsx?$/,'.js'),result.code);}else copyFileSync(path,dest);}}
walk(source);
// Node ESM also consumes this package (through test runners). Include exact
// extensions rather than relying on a browser bundler's extension inference.
function fixImports(dir){for(const item of readdirSync(dir,{withFileTypes:true})){const path=resolve(dir,item.name);if(item.isDirectory()){fixImports(path);continue;}if(!path.endsWith('.js')&&!path.endsWith('.d.ts'))continue;const text=readFileSync(path,'utf8').replace(/(from\s*|import\s*|import\(\s*)(["'])(\.[^"']+)\2/g,(all,prefix,quote,spec)=>{if(existsSync(resolve(dirname(path),spec+'.js')))return prefix+quote+spec+'.js'+quote;if(existsSync(resolve(dirname(path),spec,'index.js')))return prefix+quote+spec+'/index.js'+quote;return all;});writeFileSync(path,text);}}
fixImports(target);
console.log('Compiled Aether Sketch JavaScript and declarations.');
