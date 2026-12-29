"""Disposable CI trace of original read-only observer profiles, never upstream scripts."""
import json,re,subprocess,sys,tempfile
from pathlib import Path
TRACES='open,openat,openat2,creat,rename,renameat,renameat2,unlink,unlinkat,execve,connect'
PROTECTED=re.compile(r'"/(?:etc(?:/|")|boot(?:/|")|sys(?:/|")|lib/modules(?:/|")|usr/lib/modules(?:/|")|dev/(?:mmc|nvme|mtd|sd))')
WRITE=re.compile(r'O_WRONLY|O_RDWR|O_CREAT|O_TRUNC|\b(?:creat|rename(?:at2?)?|unlink(?:at)?)\(')
def summarize(lines):
    result={'read_open_attempts':0,'write_open_or_mutation_attempts':0,'protected_write_attempts':0,'executions':0,'socket_connections':0}
    for line in lines:
        if 'execve(' in line:result['executions']+=1
        if 'connect(' in line:result['socket_connections']+=1
        if re.search(r'\b(?:open(?:at2?)?|creat|rename(?:at2?)?|unlink(?:at)?)\(',line):
            writes=bool(WRITE.search(line))
            result['write_open_or_mutation_attempts' if writes else 'read_open_attempts']+=1
            if writes and PROTECTED.search(line):result['protected_write_attempts']+=1
    return result
def main():
    root=Path('/usr/lib/axion/observers')
    profiles=sorted(root.glob('*.json'));assert len(profiles)>=70
    results={}
    code='import sys,json; sys.path.insert(0,"/usr/lib/axion"); from observer import observe; observe(json.load(open(sys.argv[1])))'
    with tempfile.TemporaryDirectory() as tmp:
        trace=Path(tmp)/'trace.txt'
        for profile in profiles:
            subprocess.run(['strace','-f','-qq','-s','256','-e','trace='+TRACES,'-o',str(trace),sys.executable,'-I','-c',code,str(profile)],
                check=True,timeout=60,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            stats=summarize(trace.read_text(errors='replace').splitlines())
            assert stats['protected_write_attempts']==0,(profile.name,stats)
            results[profile.stem]=stats
    Path('out/trace-results.json').write_text(json.dumps(results,indent=2))
    print('Traced observer profiles:',len(results))
if __name__=='__main__':main()
