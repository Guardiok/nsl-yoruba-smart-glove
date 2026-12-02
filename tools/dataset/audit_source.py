#!/usr/bin/env python3
"""Audit selected original DU-ASL trials without altering any sensor values."""
from pathlib import Path,PurePosixPath
import csv,io,json,math,hashlib,re,struct,collections,statistics,time
if not __debug__:
 raise RuntimeError('Validation requires assertions: run without Python -O.')

ROOT=Path(__file__).resolve().parents[2]; WORK=ROOT/'data/generated/audit'
SOURCE=ROOT/'data/source/ASL-Sensor-Dataglove-Dataset.zip'
CHANNELS=['Qw','Qx','Qy','Qz','GYRx','GYRy','GYRz','ACCx','ACCy','ACCz','ACCx_body','ACCy_body','ACCz_body','ACCx_world','ACCy_world','ACCz_world']
WORDS=['good','goodbye','hello','hungry','me','no','please','sorry','yes','you']
CLASSES=sorted(set('abcdefghijklmnopqrstuvwxyz')|set(WORDS))
FULL=['flex_1','flex_2','flex_3','flex_4','flex_5']+CHANNELS
# Full selected-source audit found two true inter-trial pauses near69.9ms.
# All observed within-trial intervals are <=30.674ms. A50ms threshold keeps
# these shorter boundaries without splitting any150-sample gesture burst.
GAP_S=.050
PACK=struct.Struct('<16f')

def sid(v):
 n=float(v)
 if not math.isfinite(n) or not n.is_integer():raise ValueError('invalid participant ID')
 return f'{int(n):03d}'

def parse_recording(raw,member):
 """Return original strings, parsed metadata, and gap-delimited row segments."""
 rd=csv.reader(io.StringIO(raw.decode('utf-8-sig')));header=next(rd)
 if header!=['timestamp','user_id']+FULL:raise ValueError(f'Unexpected source schema: {header}')
 rows=[r for r in rd if r and any(x.strip() for x in r)]
 for i,r in enumerate(rows):
  if len(r)!=len(header):raise ValueError(f'Column count mismatch at data row {i+1}')
 times=[];subjects=[];segments=[];start=0
 for i,r in enumerate(rows):
  t=float(r[0])
  if not math.isfinite(t):raise ValueError(f'Invalid timestamp at data row {i+1}')
  sub=sid(r[1]);times.append(t);subjects.append(sub)
  if i and (sub!=subjects[i-1] or t<=times[i-1] or t-times[i-1]>GAP_S):
   segments.append((start,i));start=i
 if rows:segments.append((start,len(rows)))
 return rows,times,subjects,segments

def main():
 global SOURCE,WORK
 import zipfile,argparse
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('source_zip',type=Path)
 ap.add_argument('--work',type=Path,default=WORK)
 ap.add_argument('--reference-csv',type=Path,default=ROOT/'data/source/optional_reference_you.csv')
 args=ap.parse_args();SOURCE=args.source_zip.resolve();WORK=args.work.resolve();WORK.mkdir(parents=True,exist_ok=True)
 h=hashlib.md5()
 with SOURCE.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 if h.hexdigest()!='2e3c1ab545d8475ffca7326b89a759f2':
  raise ValueError('Source ZIP is not the pinned public DU-ASL v2 archive; refuse a silent dataset substitution')
 t0=time.monotonic();sources=[];trials=[];excluded=[];duplicates=collections.defaultdict(list);ranges={c:[float('inf'),float('-inf')] for c in CHANNELS};boundary_gaps=[]
 subjects=set();alllabels=collections.Counter();selected_count=0
 with zipfile.ZipFile(SOURCE) as z:
  csvs=sorted(n for n in z.namelist() if n.endswith('.csv'))
  matchers=[]
  for name in csvs:
   m=re.fullmatch(r'ASL-Sensor-Dataglove-Dataset/(\d{3})/([a-z]+)\.csv',name)
   if not m:raise ValueError(f'Unexpected dataset path {name}')
   subjects.add(m[1]);alllabels[m[2]]+=1
   if m[2] in CLASSES:matchers.append((name,m[1],m[2]))
  for fi,(name,folder_subject,label) in enumerate(matchers,1):
   raw=z.read(name);digest=hashlib.sha256(raw).hexdigest()
   src={'source_member':name,'participant':folder_subject,'label':label,'source_sha256':digest,'bytes':len(raw)}
   try:rows,times,ids,segments=parse_recording(raw,name)
   except (ValueError,UnicodeError,StopIteration) as e:
    src.update({'status':'excluded source','reason':str(e)});sources.append(src);excluded.append({'source_member':name,'reason':str(e)});continue
   src.update({'row_count':len(rows),'segments_found':len(segments),'recorded_user_ids':sorted(set(ids)),'accepted_trials':0,'status':'audited'})
   boundary_gaps.extend((times[a]-times[a-1])*1000 for a,b in segments if a>0)
   if set(ids)!={folder_subject}:
    src.update({'status':'excluded source','reason':'Recorded participant IDs do not match folder; subject-disjoint split cannot be certified'})
    sources.append(src);excluded.append({'source_member':name,'reason':src['reason'],'recorded_user_ids':sorted(set(ids))});continue
   for segment_no,(a,b) in enumerate(segments,1):
    if b-a!=150:
     excluded.append({'source_member':name,'segment':segment_no,'first_data_row':a+1,'last_data_row':b,'sample_count':b-a,'reason':'Gap-delimited segment is not150samples; no padding, truncation or interpolation applied'});continue
    h=hashlib.sha256();bad=None;trial_ranges={c:[float('inf'),float('-inf')] for c in CHANNELS}
    for row_no in range(a,b):
     values=[]
     for ci,c in enumerate(CHANNELS,7):
      try:v=float(rows[row_no][ci])
      except ValueError:bad=f'Non-numeric {c} at data row {row_no+1}';break
      if not math.isfinite(v):bad=f'Nonfinite {c} at data row {row_no+1}';break
      values.append(v)
     if bad:break
     try:h.update(PACK.pack(*values))
     except OverflowError:bad=f'Out-of-float32-range signal at data row {row_no+1}';break
     for c,v in zip(CHANNELS,values):trial_ranges[c][0]=min(trial_ranges[c][0],v);trial_ranges[c][1]=max(trial_ranges[c][1],v)
    if bad:
     excluded.append({'source_member':name,'segment':segment_no,'first_data_row':a+1,'last_data_row':b,'sample_count':150,'reason':bad});continue
    for c,(lo,hi) in trial_ranges.items():ranges[c][0]=min(ranges[c][0],lo);ranges[c][1]=max(ranges[c][1],hi)
    feature_hash=h.hexdigest();key=f'{folder_subject}/{label}/{segment_no:02}'
    dt=[(times[k]-times[k-1])*1000 for k in range(a+1,b)]
    tr={'trial_key':key,'source_member':name,'participant':folder_subject,'label':label,'segment':segment_no,'first_data_row':a+1,'last_data_row':b,'sample_count':150,'first_source_timestamp':rows[a][0],'last_source_timestamp':rows[b-1][0],'source_first_to_last_ms':(times[b-1]-times[a])*1000,'source_dt_min_ms':min(dt),'source_dt_max_ms':max(dt),'source_dt_mean_ms':statistics.mean(dt),'source_dt_outside_5_to_15_ms':sum(x<5 or x>15 for x in dt),'feature_sha256_float32':feature_hash,'source_sha256':digest}
    trials.append(tr);duplicates[feature_hash].append(key);src['accepted_trials']+=1
   sources.append(src)
   if fi%150==0:print(f'Audited {fi}/{len(matchers)} selected recordings; accepted {len(trials)} trials',flush=True)
  # This verifies whether the previously uploaded example is byte-identical.
  up=args.reference_csv;public_you='ASL-Sensor-Dataglove-Dataset/008/you.csv'
  same_you=(hashlib.sha256(up.read_bytes()).hexdigest()==hashlib.sha256(z.read(public_you)).hexdigest()) if up.is_file() else None
 counts=collections.Counter(t['label'] for t in trials)
 dup={h:keys for h,keys in duplicates.items() if len(keys)>1}
 summary={'source_csv_count':len(csvs),'source_classes':dict(sorted(alllabels.items())),'source_participants':sorted(subjects),'selected_source_csv_count':len(matchers),'selected_classes':CLASSES,'removed_class_names':sorted(set(alllabels)-set(CLASSES)),'input_channel_count':21,'output_channels':CHANNELS,'output_channel_count':16,'accepted_trials':len(trials),'accepted_source_recordings':sum(s.get('accepted_trials',0)>0 for s in sources),'retained_rows':len(trials)*150,'class_trial_counts':dict(sorted(counts.items())),'excluded_source_or_segment_count':len(excluded),'exact_duplicate_imu_window_groups':len(dup),'exact_duplicate_imu_window_trials':sum(len(x) for x in dup.values()),'source_channel_ranges':ranges,'source_trial_timing':{'min_first_to_last_ms':min(t['source_first_to_last_ms'] for t in trials),'max_first_to_last_ms':max(t['source_first_to_last_ms'] for t in trials),'trials_with_dt_outside_5_to_15_ms':sum(t['source_dt_outside_5_to_15_ms']>0 for t in trials),'source_dt_min_ms':min(t['source_dt_min_ms'] for t in trials),'source_dt_max_ms':max(t['source_dt_max_ms'] for t in trials)},'uploaded_you_csv_matches_public_008_you_byte_for_byte':same_you,'gap_threshold_ms':GAP_S*1000,'inter_trial_gap_min_ms':min(boundary_gaps),'inter_trial_gap_max_ms':max(boundary_gaps),'duration_seconds':round(time.monotonic()-t0,2),'note':'No denoising, amplitude normalization, feature conversion, row interpolation or classification performed. Hashes use float32 projection to match embedded input precision.'}
 (WORK/'source_audit.json').write_text(json.dumps(summary,indent=2)+'\n')
 (WORK/'accepted_trials.json').write_text(json.dumps(trials,indent=2)+'\n')
 (WORK/'source_recordings.json').write_text(json.dumps(sources,indent=2)+'\n')
 (WORK/'excluded_segments.json').write_text(json.dumps(excluded,indent=2)+'\n')
 (WORK/'duplicate_windows.json').write_text(json.dumps(dup,indent=2)+'\n')
 print(json.dumps(summary,indent=2),flush=True)
 if excluded:print('EXCLUSIONS:',json.dumps(excluded[:12],indent=2))
 if dup:print('DUPLICATE EXAMPLES:',json.dumps(list(dup.items())[:3],indent=2))

if __name__=='__main__':main()
