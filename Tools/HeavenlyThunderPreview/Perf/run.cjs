// node Tools/HeavenlyThunderPreview/Perf/run.cjs [宽x高 ...]；NODE_PATH 指向装有 playwright 的目录。
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {spawnSync}=require('node:child_process'),{pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'../../..'),kl=path.resolve(root,'../KL');
const work=path.join(root,'.vissandbox/thunder-cost'),compiler=path.join(work,'compiler');
const read=p=>fs.readFileSync(path.resolve(__dirname,p),'utf8').replaceAll('\r\n','\n');
const run=(cwd,exe,args)=>{
    const p=spawnSync(exe,args,{cwd,windowsHide:true,stdio:['ignore','inherit','inherit'],timeout:180000});
    if(p.error)throw p.error;
    assert.equal(p.status,0,exe+' failed');
};
function replace(text,from,to){
    const result=text.replace(from,to);
    assert.notEqual(result,text,String(from));return result;
}
function build(cpuOnly){
    fs.mkdirSync(work,{recursive:true});
    fs.copyFileSync(path.join(__dirname,'Paths.cs.txt'),path.join(work,'Paths.cs'));
    fs.writeFileSync(path.join(work,'Paths.csproj'),`<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
        <OutputType>Exe</OutputType><TargetFramework>net$(NETCoreSdkVersion.Split('.')[0]).0</TargetFramework>
        <EnableDefaultCompileItems>false</EnableDefaultCompileItems></PropertyGroup>
        <ItemGroup><Compile Include="Paths.cs"/></ItemGroup></Project>`);
    run(work,'dotnet',['run','-c','Release','--project','Paths.csproj']);
    if(cpuOnly)return;
    const content=path.join(compiler,'Content');
    fs.mkdirSync(content,{recursive:true});
    const src=read('../index.html');
    let shader=read('Replay.fx.txt');
    for(const name of ['strokeProgram','spriteProgram']) {
        const glsl=src.split(`const ${name}=`)[1].split('void main(){')[1].split('}`);')[0];
        const ps=glsl.replace(/\/\/.*$/gm,'').replaceAll('vec3(1.)','float3(1,1,1)')
            .replace(/\bvec([234])\(/g,'float$1(').replace(/\bvec([234]) /g,'float$1 ')
            .replaceAll('noise(','fieldNoise(').replaceAll('mix(','lerp(').replaceAll('mod(','fmod(')
            .replace('texture(arcAtlas,uv)','tex2Dlod(arcAtlas,float4(uv,0,0))').replace('frag=','return ');
        shader=replace(shader,`/* ${name} */`,ps);
    }
    for(const file of fs.readdirSync(path.join(kl,'Effects')).filter(n=>n==='XNBCompiler.exe'||n.endsWith('.dll')))
        fs.copyFileSync(path.join(kl,'Effects',file),path.join(compiler,file));
    fs.writeFileSync(path.join(content,'Replay.fx'),shader);
    const xnb=path.join(content,'Replay.xnb');
    if(fs.existsSync(xnb))fs.unlinkSync(xnb);
    const runner=path.join(compiler,'CompileSheet.exe');
    run(compiler,path.join(process.env.WINDIR,'Microsoft.NET/Framework/v4.0.30319/csc.exe'),
        ['/nologo','/platform:x86',`/out:${runner}`,path.resolve(__dirname,'../../ShardbindPreview/CompileSheet.cs.txt')]);
    run(compiler,runner,[path.join(compiler,'XNBCompiler.exe'),path.join(content,'Replay.fx'),content]);
    assert.ok(fs.existsSync(xnb),'Replay.xnb 未生成，检查 compiler/logfile.txt');
    // 只改生成目录里的入口和画幅。保留火龙卷两层绘制、正式素材和 KL 的 Roslyn 抽取器。
    const base='../../FireTornadoLookPreview/';
    let host=read(base+'Program.cs.txt');
    host=replace(host,'const int Height = 1400;', 'readonly int Height;');
    host=replace(host,'Width = wideOpening ? 1760 : 1000;', 'Width = int.Parse(Environment.GetCommandLineArgs()[4]); Height = int.Parse(Environment.GetCommandLineArgs()[5]);');
    host=replace(host,'Width * .5f, 640','Width * .5f, Height * .5f');
    host=replace(host,/if \(ShowOpening\) ExportOpening\(\);[\s\S]*?else Execute\(\);/,'BenchmarkThunder();');
    host=replace(host,'ShowOpening ? 5 : 4','5'); // KL/Configs/BloomConfig.cs
    fs.writeFileSync(path.join(work,'Program.cs'),host);
    fs.copyFileSync(path.join(__dirname,'Replay.cs.txt'),path.join(work,'Replay.cs'));
    fs.writeFileSync(path.join(work,'Cost.csproj'),replace(read(base+'Preview.csproj.txt'),'Include="Program.cs"','Include="Program.cs;Replay.cs"'));
    run(work,'dotnet',['build','Cost.csproj','-c','Release','-o','bin/bench',`-p:KLPath=${kl}`,`-p:ElainaPath=${root}`,
        `-p:TmlPath=${process.env.TML_PATH||'D:/Steam/steamapps/common/tModLoader'}`,'--nologo','-v:q']);
}

async function capture(browser,w,h,dir){
    const page=await browser.newPage({viewport:{width:w,height:h},reducedMotion:'no-preference'});
    page.on('pageerror',e=>{throw e});
    await page.goto(pathToFileURL(path.resolve(__dirname,'../index.html')).href+'?t=0&seed=227');
    // 截在 WebGL 提交前，保留网页的所有细弧、余电、尖刺等实例参数。同步与错峰都用两道最大终击。
    const data=await page.evaluate(([w,h])=>{
        if(!world||!strikes.length||gl.getError())throw Error('无法取样白天森林');
        W=H*w/h;pixel=H/h;fit=min(1,W/1320);roll();
        const strength=max(...strikes.map(s=>s.size));
        const a=makeStrike(2,.35,178,strength,134),b=makeStrike(2,.65,-152,strength,683);
        const cases=[];
        let lighting;
        // 保留合成参数；不捕获浏览器背景、HUD 和风暴场景。
        composite=(_storm,flash,_cast,n)=>{
            if(n>2)throw Error('超出双雷上限');
            lighting=[flash,0,0,1,0,0,0,1,0];
            for(let i=0;i<n*4;i++)lighting[i+1]=lights[i];
        };
        function encode(batch){
            const bytes=new Uint8Array(batch.data.buffer,0,batch.used*4);batch.used=0;
            let raw='';for(let i=0;i<bytes.length;i+=16384)raw+=String.fromCharCode(...bytes.subarray(i,i+16384));
            return btoa(raw);
        }
        function sweep(group,start,end,origin){
            for(let frame=start;frame<=end;frame++){
                time=origin+frame/60;render();
                if(lines.used+sprites.used>0)cases.push([group,frame,encode(lines),encode(sprites),lighting]);
            }
        }
        strikes=[a,b];sweep('Pair',-4,24,2);sweep('Afterglow',25,64,2);
        a.at-=9/60;sweep('Stagger',-4,24,2);
        const r=randomStream(254488);
        return {cases,strength,noise:encode({data:Uint8Array.from({length:65536},()=>r(0,256)),used:16384})};
    },[w,h]);
    await page.close();
    console.log(w,h,'pair size',data.strength,'frames',data.cases.length);
    fs.mkdirSync(dir,{recursive:true});
    fs.writeFileSync(path.join(dir,'noise.bin'),Buffer.from(data.noise,'base64'));
    const batch=[];
    for(const [group,frame,lines,sprites,lighting] of data.cases){
        const a=Buffer.from(lines,'base64'),b=Buffer.from(sprites,'base64');
        const sizes=new Int32Array([['Pair','Afterglow','Stagger'].indexOf(group),frame,a.length/48,b.length/48]);
        batch.push(Buffer.from(sizes.buffer),a,b,Buffer.from(new Float32Array(lighting).buffer));
    }
    fs.writeFileSync(path.join(dir,'batches.bin'),Buffer.concat(batch));
}
(async()=>{
    const cpuOnly=process.argv.includes('--cpu');
    build(cpuOnly);
    if(cpuOnly)return;
    const {chromium}=require('playwright');
    const dims=process.argv.length>2?process.argv.slice(2):['1920x1080','3840x2160'];
    const browser=await chromium.launch({channel:'chrome',headless:true});
    for(const size of dims){
        assert.match(size,/^\d+x\d+$/);
        const [w,h]=size.split('x').map(Number);
        await capture(browser,w,h,path.join(work,size));
    }
    await browser.close();
    for(const size of dims)run(work,'dotnet',['bin/bench/Cost.dll',kl,path.join(work,size),root,...size.split('x')]);
})();
