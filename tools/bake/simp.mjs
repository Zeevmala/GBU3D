// node simp.mjs in.json : simplify {pos,uv,nrm,idx,n,err} raw files to out index
import fs from 'fs'; import {createRequire} from 'module'; const rq=createRequire(process.cwd() + '/'); const {MeshoptSimplifier:M}=await import(rq.resolve('meshoptimizer')); await M.ready; M.useExperimentalFeatures=true;
const d=process.argv[2],f=(n,T)=>{const b=fs.readFileSync(d+n);return new T(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))}; const p=f('p',Float32Array),a=f('a',Float32Array),i=f('i',Uint32Array);
const [r,e]=M.simplifyWithAttributes(i,p,3,a,5,[.5,.5,.5,.3,.3],null,+process.argv[3]*3,1,process.argv[4]?[process.argv[4]]:[]); fs.writeFileSync(d+'o',Buffer.from(r.buffer,r.byteOffset,r.byteLength)); console.log(i.length/3,'->',r.length/3,e.toFixed(4));
