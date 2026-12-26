import {build} from 'esbuild'
import {readFileSync,writeFileSync} from 'node:fs'
const result=await build({entryPoints:['main.js'],bundle:true,minify:true,write:false})
const html=readFileSync('template.html','utf8').replace('/*APP*/',()=>result.outputFiles[0].text)
writeFileSync('../Cancha.html',html+'<!--\n'+readFileSync('node_modules/three/LICENSE','utf8')+'-->')
