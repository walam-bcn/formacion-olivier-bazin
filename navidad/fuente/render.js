const {chromium}=require('playwright'),fs=require('fs'),http=require('http'),path=require('path');
const [,,W,H,mode,...r]=process.argv;
(async()=>{const srv=http.createServer((q,s)=>{const f=path.join(__dirname,q.url.split('?')[0]);fs.existsSync(f)&&fs.statSync(f).isFile()?s.end(fs.readFileSync(f)):(s.statusCode=404,s.end())}).listen(0);
const b=await chromium.launch({args:['--use-angle=swiftshader','--use-gl=angle','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage();
p.on('console',m=>console.log(m.text()));p.on('pageerror',e=>console.log('ERR',e));
await p.goto(`http://localhost:${srv.address().port}/index.html`);const end=await p.evaluate(([w,h])=>init(w,h),[+W,+H]);
const shot=async(t,f)=>{const d=await p.evaluate(t=>{draw(t);return document.getElementById('c').toDataURL('image/jpeg',.96)},t);fs.writeFileSync(f,Buffer.from(d.split(',')[1],'base64'))};
if(mode=='t'){for(const t of r){const a=Date.now();await shot(+t,`t_${W}_${t}.jpg`);console.log(t,Date.now()-a,'ms')}}
else{const [i,n,dir,fps]=[+r[0],+r[1],r[2],+r[3]];fs.mkdirSync(dir,{recursive:true});for(let k=i;k<end*fps;k+=n){const f=`${dir}/${String(k).padStart(5,'0')}.jpg`;if(!fs.existsSync(f))await shot(k/fps,f)}}
await b.close();srv.close()})()
