const fs=require('fs'),vm=require('vm'),assert=require('assert')
const ctx={uci:{get:()=> 'nvme0n1'},E:(tag,text)=>text}
for(let n of ['parseInterrupts','disk'])vm.runInNewContext(fs.readFileSync('/usr/lib/axion/'+n+'.js','utf8'),ctx)
assert.equal(ctx.parseInterrupts(' CPU0 CPU1\n 9: 23 10 PCI').hw[0].total,33)
assert.equal(ctx.disk([{name:'nvme0n1',model:' P310 '}],['model'],1),'P310')
new vm.Script(fs.readFileSync('/usr/lib/axion/index.html','utf8').split('<script>')[1].split('</script>')[0])
