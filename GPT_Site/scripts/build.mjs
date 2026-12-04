import {mkdir,copyFile,readFile,writeFile} from 'node:fs/promises';
await mkdir('dist/server',{recursive:true});
await mkdir('dist/.openai',{recursive:true});
const manifest=JSON.parse(await readFile('.openai/hosting.json','utf8'));
delete manifest.static;
await writeFile('.openai/hosting.json',JSON.stringify(manifest,null,2)+'\n');
await copyFile('worker/index.js','dist/server/index.js');
await copyFile('.openai/hosting.json','dist/.openai/hosting.json');
console.log('Built ATINO authenticated HTTPS proxy.');
