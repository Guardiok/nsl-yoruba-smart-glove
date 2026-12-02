#!/usr/bin/env python3
"""Read-only checks. Does NOT create/copy/rename/delete audio or confirm pronunciation."""
from pathlib import Path
import argparse,csv,hashlib,json,shutil,subprocess,sys

def check(root,probe=False):
    root=Path(root)
    if not root.is_dir():raise ValueError('Card/directory does not exist: '+str(root))
    directory=next((p for p in root.iterdir() if p.is_dir() and p.name.casefold()=='mp3'),root/'mp3')
    manifest=Path(__file__).resolve().parents[1]/'docs/audio_manifest.csv'
    rows=list(csv.DictReader(manifest.open(encoding='utf-8-sig',newline='')))
    present={p.name.casefold():p for p in directory.iterdir() if p.is_file()} if directory.is_dir() else {}
    results=[]
    if probe and not shutil.which('ffprobe'):raise ValueError('--probe requested but ffprobe is not installed/on PATH.')
    for row in rows:
        name=Path(row['Relative path']).name;p=present.get(name.casefold());item={'track':int(row['Track']),'label':row['Source label'],'expected_path':row['Relative path'],'text':row['Display / recording prompt']}
        if not p:item['status']='MISSING'
        elif p.stat().st_size==0:item['status']='EMPTY_NOT_AUDIO'
        else:
            item.update(status='NONEMPTY_NAME_PRESENT',bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
            if probe:
                r=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_name,codec_type','-of','json',str(p)],capture_output=True,text=True)
                if r.returncode:item.update(status='PROBE_FAILED',error=r.stderr.strip()[:300])
                else:
                    metadata=json.loads(r.stdout);audio=[s for s in metadata.get('streams',[]) if s.get('codec_type')=='audio']
                    item['probe']=metadata
                    if not any(s.get('codec_name')=='mp3' for s in audio):item['status']='NOT_MP3_AUDIO'
        results.append(item)
    expected={Path(r['Relative path']).name.casefold() for r in rows}
    extras=sorted(p.name for name,p in present.items() if name not in expected)
    ok=all(r['status']=='NONEMPTY_NAME_PRESENT' for r in results)
    return {'status':'STRUCTURAL_PASS_NOT_LANGUAGE_VALIDATION' if ok else 'INCOMPLETE_OR_INVALID','expected_tracks':35,'silent_v_has_no_file':True,'present_nonempty_expected_tracks':sum(r['status']=='NONEMPTY_NAME_PRESENT' for r in results),'probe_requested':probe,'pronunciation_or_meaning_verified':False,'extra_files_not_deleted':extras,'records':results}

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('card_directory');a.add_argument('--probe',action='store_true');a.add_argument('--report',help='Optional NEW JSON report path; refuses to overwrite an existing file.');args=a.parse_args()
    try:report=check(args.card_directory,args.probe)
    except (ValueError,OSError,json.JSONDecodeError) as e:print('CHECK ERROR:',e,file=sys.stderr);return 2
    if args.report:
        try:
            with Path(args.report).open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
        except OSError as e:print('Could not create new report:',e,file=sys.stderr);return 2
    print(json.dumps(report,ensure_ascii=False,indent=2));return 0 if report['status'].startswith('STRUCTURAL_PASS') else 1
if __name__=='__main__':sys.exit(main())
