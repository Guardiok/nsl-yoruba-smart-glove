#!/usr/bin/env python3
"""Build and independently verify an IMU-only 36-class DU-ASL import package.

Usage (Python 3.9+, standard library only):
 python audit_source.py ORIGINAL.zip --work AUDIT
 python build_package.py ORIGINAL.zip --audit AUDIT --output OUTPUT
"""
from pathlib import Path
import argparse,csv,io,json,hashlib,zipfile,collections,struct,math,time,gzip
if not __debug__:
 raise RuntimeError('Validation requires assertions: run without Python -O.')
from audit_source import CHANNELS,CLASSES,WORDS,parse_recording

SOURCE_MD5='2e3c1ab545d8475ffca7326b89a759f2'
SOURCE_URL='https://ndownloader.figshare.com/files/35776586'
DOI='https://doi.org/10.6084/m9.figshare.20031017.v2'
SALT='DUASL_IMU36_subject_split_v1'
PACK=struct.Struct('<16f')


def digest(path,alg='sha256'):
 h=hashlib.new(alg)
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()


def json_bytes(v):return (json.dumps(v,indent=2,ensure_ascii=False)+'\n').encode()


def csv_bytes(rows,header):
 s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\n');w.writerow(header);w.writerows(rows);return s.getvalue().encode()


def dict_csv(rows):
 s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);return s.getvalue().encode()


def put(z,name,payload):
 # Fixed ZIP member time enables stable data entries across builds. This is
 # not a capture date; source epoch timestamps are retained in the manifest.
 i=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16
 z.writestr(i,payload,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)


def text_hash(rows):
 h=hashlib.sha256()
 for row in rows:h.update(b'\x1f'.join(x.encode('utf-8') for x in row)+b'\x1e')
 return h.hexdigest()


def render_readme(summary,split):
 return f'''# IMU-only DU-ASL | 36 classes | Edge Impulse preparation

## Status
This package PREPARES DATA ONLY. No model has been trained or deployed, and no
classification accuracy, latency, battery result or spoken-output result is claimed.

## Contents and exact coverage
- Source: Faisal, Md. Ahasan Atick (2022), DU-ASL-DATA-GLOVE-DB, version 2.
- Dataset DOI: {DOI}
- Public archive: {SOURCE_URL}
- Original archive MD5: {SOURCE_MD5}
- License: CC BY 4.0, https://creativecommons.org/licenses/by/4.0/.
- Kept 26 letters a-z and these 10 words: {', '.join(WORDS)}.
- Excluded word classes: bad, deaf, fine, thankyou.
- Audited 900 selected source CSVs from 25 participants; recovered 9,000 trials.
- Training: 7,200 trials from 20 participants; testing: 1,800 from 5 participants.
- Per class: 200 training and 50 testing trials. Every trial has 150 rows.
- 16 IMU-derived channels at nominal 100 Hz; 2,400 input values per model window.
- training/ and testing/ contain ONLY data CSVs; info.labels explicitly assigns
  each sample's category, class and participant metadata for the CLI uploader.
- trial_manifest.csv records every output file, source file/rows/timestamps,
  hashes, label, participant, category and original timing statistics.
- source_recordings.csv, source_audit.json, class_counts.csv, subject_split.json,
  preparation_summary.json and PACKAGE_VALIDATION.json document the preparation.
- tools/ contains the standard-library Python audit and packaging scripts.

## Exact ordered sensor columns
{', '.join(CHANNELS)}

CSV header = timestamp followed by those 16 channels. timestamp is RELATIVE
MILLISECONDS (0, 10, ..., 1490), not a learned input. Original user_id is metadata,
not a sensor column. No flex_1 through flex_5 values remain in the model inputs.
These 16 columns include derived quantities; they are not 16 independent sensors.
Source class strings stay lowercase. Display capitalization is separate, and
new exported class indices must be read from the actual new model library.

## Values and trial boundaries
All retained IMU value strings are copied from the original source with no
amplitude scaling, clipping, denoising, interpolation, padding, row shuffling,
quaternion sign changes or coordinate/gyro-unit conversion. A fresh model/scaler
is required; the old 21-axis model and 3,150-value scaler cannot be reused.

Trials were reconstructed from timestamps using a 50 ms inter-record gap
threshold. Full-source inspection found two inter-trial gaps near 69.9 ms
(007/x.csv and 023/a.csv), so the earlier 100 ms helper threshold would merge their
last two trials. The final 50 ms threshold recovers all ten 150-row trials in every
selected source file. The maximum observed within-trial interval is
{summary['source_timing']['source_dt_max_ms']:.6f} ms and minimum inter-trial gap is
{summary['source_timing']['inter_trial_gap_min_ms']:.6f} ms. No boundary was invented
by blindly splitting an arbitrary continuous recording, and no rows were lost.

Output timestamps use nominal 10 ms row indexing; this is retimestamping, NOT
reconstruction of perfectly regular physical timing. Original first/last times
and interval statistics remain in trial_manifest.csv. In the source,
{summary['source_timing']['trials_with_dt_outside_5_to_15_ms']} trials have at least one interval outside 5-15 ms; they were retained without
interpolation. Do not call this proof that the original acquisition was jitter-free.

## New participant-separated split (not the old Studio project split)
Training: {', '.join(split['training_subjects'])}
Testing: {', '.join(split['testing_subjects'])}

The split was fixed BEFORE new model training: SHA256 ranking using salt
{SALT!r}, with 001 and 008 kept in training because their reference examples
had already been inspected/used for source replay. No performance-based selection
was used. No participant occurs in both categories. All recorded user IDs were
checked against their source folders. No exact duplicate float32 IMU window was
found across the entire selected set.

Keep testing subjects held out. Train a NEW model from scratch; do not reuse old
weights that may already have seen those participants. A default random
train/validation split inside Studio does NOT become participant-independent
validation merely because this outer test split is subject-disjoint. Report the
actual validation method, and use the untouched testing category for final results.

## Import and training: read IMPORT_GUIDE.md
Use a SEPARATE 16-axis experiment project. Do not mix these samples with old
21-axis data. Configure the CSV Wizard using one existing training CSV first;
this sets the import schema but does not itself import the dataset. Then import
with explicit categories/labels, preferably the included info.labels.

Recommended input: 100 Hz, 1,500 ms window, 150 samples, 16 axes, 2,400 raw features.
Keep the initial network deployment-compatible: the existing LSTM 32 -> LSTM 16
-> last timestep -> Dense 16 ReLU design, with a new Dense 36 softmax output.
Train from scratch rather than changing to BiLSTM and changing features at once.
Any normalization must be fitted from training data only and exported with the
new model; do not double-normalize live inputs. The actual resulting export,
not a handwritten dimension change, is authoritative.

## Reproduce the preparation (Python 3.9+, standard library only)
Download the pinned public ZIP from the source URL above; keep it unchanged.
Run these from the extracted package folder, using a NEW output directory:

    python tools/audit_source.py "PATH/ASL-Sensor-Dataglove-Dataset.zip" --work audit_run
    python tools/build_package.py "PATH/ASL-Sensor-Dataglove-Dataset.zip" --audit audit_run --output rebuilt_package

The audit verifies the source archive MD5. If you still have the original
uploaded YOU example, optionally pass --reference-csv "PATH/you.csv" to the audit;
otherwise that historical byte-match check is null, not a failed dataset check.
The builder refuses to overwrite an existing final ZIP. Do not use Python -O:
assertions are part of the validation. All data filenames/CSV content and the
subject split are deterministic. Timing fields and optional historical checks
may differ, so the whole ZIP need not have an identical checksum on another run.
The checked final package has its SHA256 checksum in the accompanying download
receipt; every source/output trial also has independent hashes in the manifest.

## Limits and report wording
All 36 classes are included because requested; this is dataset coverage, not
proof that one wrist/back-of-hand IMU can distinguish static finger-only postures.
Source test performance still does not establish accuracy on the actual glove.
After training/export, IMU units, mounting, orientation conventions and capture
timing must agree with live firmware; removing flex alone does not solve those
transfer factors. Evaluate fresh labelled physical trials when power returns.

The original source is ASL, not a newly collected NSL dataset. Describe the work
as the agreed NSL-oriented proof of concept using DU-ASL source training data.
The publisher warns that some source sessions contain charger-induced AC noise;
no identifiers of those sessions were included in this archive. They were not
invented, silently excluded or described as denoised here.

A later 36-class result must not be compared against the previous 40-class model
as proof that flex removal alone improved accuracy. For an actual feature
ablation, use the SAME classes, participant split, network and evaluation method.

No files have been uploaded to Edge Impulse by this preparation, and no account
credentials or API key are required by these data-preparation scripts.
'''


def import_guide():
 return '''# Import guide — check the schema first

## First step in Studio
1. Create/open a separate project for the 16-axis IMU-only experiment. Keep the
   existing 21-axis project as the baseline; do not mix datasets/schemas.
2. Extract NSL_IMU_36_EdgeImpulse.zip to a folder on your own computer.
3. Open Data acquisition -> CSV Wizard. Select ONE CSV from training/.
   The separate CSV_Wizard_Example.csv supplied beside this ZIP is a copy of one
   existing training trial, not an additional trial.
4. Set comma separator and header present. It is multi-row time-series data;
   timestamp is in milliseconds, with nominal 10 ms spacing / 100 Hz. Only the
   16 columns Qw through ACCz_world are sensor values. There is no label column
   in the CSV; labels are explicit in info.labels or inferred from the filename.
5. Keep each 150-row file as ONE sample; do not subdivide it into shorter signs.
   If a sample-length limit is requested, use 1,500 ms or longer, not a shorter
   sub-window. Complete the wizard and check that the preview shows 16 sensor
   channels and a 10 ms interval. The wizard configures later uploads; it does
   not import all 9,000 files itself.

You can stop here and send a screenshot of the preview for a schema check.
No model training is needed just to confirm this configuration.

## Bulk import after the schema is correct
For the full 9,000 trials, the CLI manifest avoids accidental training/testing
reshuffling and retains numeric participant metadata. On YOUR computer:

    npm install -g edge-impulse-cli
    cd "FOLDER_CONTAINING_info.labels"
    edge-impulse-uploader --info-file info.labels

Log in/select the intended experiment project locally if prompted. If the CLI
remembers a different project, check/change its configuration before uploading.
The documented command to reset its remembered login/project is:

    edge-impulse-uploader --clean

Do not share your password or API key with the assistant. Keep the entire
extracted directory structure intact: info.labels paths are relative to this
folder and each category is explicitly training or testing.

Alternatively use Studio's file/folder uploader: import the training/ contents
as TRAINING and testing/ contents as TESTING, not an automatic random split.
Use filename labels (the prefix before the first dot: a, hello, etc.). Inspect
imports and confirm 7,200 training, 1,800 testing, 36 classes and 16 axes.
Preserve participant metadata via info.labels if needed; the p001 portion of
each filename also identifies its participant. Never upload manifests, tools or
this README as sensor recordings. Do not upload CSV_Wizard_Example.csv as an
extra trial. Retry failed files only, to avoid duplicating successful uploads.

Expected testing participants: 002, 004, 010, 021, 025. None may appear in training.
Every class must have 200 training trials and 50 testing trials.

## After import
- Input frequency 100 Hz; window 1,500 ms; 150 samples per window.
- Raw/pass-through 16-axis time-series input => 2,400 raw values per window.
- Fit any scaler to training data only; the old 21-axis scaler/weights do not fit.
- Start with the existing deployment-compatible LSTM design and train new weights.
- A default internal validation split may mix training participants; report it
  honestly and keep the separate five-subject testing set untouched.
- Check project quotas before a large upload/training run; account limits and
  training/deployment support have not been tested here.
- After training, evaluate the testing category and retain actual metrics, then
  export the new Arduino/C++ library for adaptation to the PlatformIO firmware.
- Do not edit a label-count or axis-count macro in the old library as a substitute
  for training/export. No 36-class or live-glove accuracy is supplied in this ZIP.

Official documentation checked for these instructions:
https://docs.edgeimpulse.com/studio/projects/data-acquisition/csv-wizard
https://docs.edgeimpulse.com/tools/clis/edge-impulse-cli/uploader
https://docs.edgeimpulse.com/studio/projects/data-acquisition/dataset/uploader
'''


def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('source_zip',type=Path)
 ap.add_argument('--audit',type=Path,required=True)
 ap.add_argument('--output',type=Path,required=True)
 args=ap.parse_args();src=args.source_zip.resolve();audit=args.audit.resolve();out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
 if digest(src,'md5')!=SOURCE_MD5:raise ValueError('Wrong public source archive MD5')
 target=out/'NSL_IMU_36_EdgeImpulse.zip'
 if target.exists():raise ValueError('Output ZIP already exists; refusing silent overwrite')
 sa=json.loads((audit/'source_audit.json').read_text())
 af=audit/'accepted_trials.json'
 if af.exists():trials=json.loads(af.read_text())
 else:
  with gzip.open(str(af)+'.gz','rt') as f:trials=json.load(f)
 recordings=json.loads((audit/'source_recordings.json').read_text())
 assert sa['accepted_trials']==len(trials)==9000 and sa['excluded_source_or_segment_count']==0
 assert len(recordings)==900 and set(sa['selected_classes'])==set(CLASSES) and len(CLASSES)==36
 assert all(r['row_count']==1500 and r['segments_found']==r['accepted_trials']==10 and r['recorded_user_ids']==[r['participant']] for r in recordings)
 assert sa['gap_threshold_ms']==50 and sa['exact_duplicate_imu_window_groups']==0
 participants=sa['source_participants'];reserved={'001','008'}
 assert len(participants)==25 and reserved<=set(participants)
 ranked=sorted(set(participants)-reserved,key=lambda s:hashlib.sha256((SALT+'|'+s).encode()).digest())
 testing=sorted(ranked[:5]);training=sorted(set(participants)-set(testing))
 split={'method':'Deterministic SHA256 participant ranking; no trial-level random split','salt':SALT,'reference_subjects_kept_in_training':sorted(reserved),'reference_reason':'001 and 008 source examples had already been inspected/used in integration checks.','training_subjects':training,'testing_subjects':testing,'original_project_split_reproduced':False,'note':'This is a newly defined source-data split, not the unknown original Edge Impulse split. Internal validation is not automatically subject-disjoint.'}
 assert len(training)==20 and len(testing)==5 and not set(training)&set(testing)
 by_source=collections.defaultdict(list)
 for t in trials:by_source[t['source_member']].append(t)
 manifest=[];info=[];counts=collections.Counter();first_preview=None
 tmp=target.with_suffix('.partial.zip');start=time.monotonic()
 with zipfile.ZipFile(src) as original,zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for si,name in enumerate(sorted(by_source),1):
   rows_meta=sorted(by_source[name],key=lambda t:t['segment']);raw=original.read(name)
   assert hashlib.sha256(raw).hexdigest()==rows_meta[0]['source_sha256']
   rows,times,subjects,segments=parse_recording(raw,name)
   assert len(rows)==1500 and len(segments)==10 and len(rows_meta)==10
   for t in rows_meta:
    a=t['first_data_row']-1;b=t['last_data_row'];participant=t['participant'];label=t['label'];seg=t['segment']
    assert b-a==150 and (a,b)==segments[seg-1]
    assert set(subjects[a:b])=={participant} and name==f'ASL-Sensor-Dataglove-Dataset/{participant}/{label}.csv'
    values=[r[7:23] for r in rows[a:b]];assert all(len(r)==16 for r in values)
    category='testing' if participant in testing else 'training'
    name_out=f'{category}/p{participant}/{label}.p{participant}.t{seg:02d}.csv'
    body=csv_bytes(([i*10]+r for i,r in enumerate(values)),['timestamp']+CHANNELS)
    put(z,name_out,body)
    m={'output_file':name_out,'category':category,'label':label,'participant':participant,'source_member':name,'source_segment':seg,'source_first_data_row_1_based':a+1,'source_last_data_row_1_based':b,'source_first_timestamp_seconds':t['first_source_timestamp'],'source_last_timestamp_seconds':t['last_source_timestamp'],'sample_count':150,'channel_count':16,'nominal_output_interval_ms':10,'source_first_to_last_ms':format(t['source_first_to_last_ms'],'.9f'),'source_dt_min_ms':format(t['source_dt_min_ms'],'.9f'),'source_dt_max_ms':format(t['source_dt_max_ms'],'.9f'),'source_dt_outside_5_to_15_ms':t['source_dt_outside_5_to_15_ms'],'source_sha256':t['source_sha256'],'output_csv_sha256':hashlib.sha256(body).hexdigest(),'feature_sha256_float32':t['feature_sha256_float32'],'feature_sha256_utf8_tokens':text_hash(values)}
    manifest.append(m);counts[(category,label)]+=1
    info.append({'path':name_out,'category':category,'label':{'type':'label','label':label},'metadata':{'participant':participant,'source_trial':seg,'source_dataset':'DU-ASL-DATA-GLOVE-DBv2','feature_variant':'imu16','source_file':name}})
    if first_preview is None and category=='training':first_preview=(name_out,body)
   if si%150==0:print(f'Packaged {si}/900 source recordings ({len(manifest)} trials), ZIP data {z.fp.tell()/1024**2:.1f}MiB',flush=True)
  assert len(manifest)==9000 and all(counts[('training',c)]==200 and counts[('testing',c)]==50 for c in CLASSES)
  summary={'source_doi':DOI,'source_url':SOURCE_URL,'source_md5':SOURCE_MD5,'source_sha256':digest(src),'license':'CC BY 4.0','class_count':36,'class_labels':CLASSES,'word_labels':WORDS,'excluded_class_labels':sa['removed_class_names'],'channel_count':16,'channels':CHANNELS,'time_steps_per_trial':150,'nominal_sampling_hz':100,'nominal_interval_ms':10,'nominal_window_ms':1500,'raw_values_per_window':2400,'source_recordings':900,'participants':25,'total_trials':9000,'training_trials':7200,'testing_trials':1800,'training_participants':20,'testing_participants':5,'trials_per_class':250,'training_trials_per_class':200,'testing_trials_per_class':50,'retained_sensor_rows':1350000,'retained_sensor_values':21600000,'new_subject_split':split,'source_timing':{**sa['source_trial_timing'],'inter_trial_gap_min_ms':sa['inter_trial_gap_min_ms'],'gap_threshold_ms':sa['gap_threshold_ms']},'zero_or_imputed_flex_features':False,'source_numeric_strings_unchanged':True,'retimestamped_to_nominal_ms':True,'interpolation_or_smoothing':False,'exclusions':[],'exact_duplicate_float32_imu_windows':0,'uploaded_you_matches_original_public_008_you':sa['uploaded_you_csv_matches_public_008_you_byte_for_byte'],'model_trained':False,'model_accuracy':None,'live_glove_accuracy':None,'split_was_not_the_original_studio_split':True}
  classrows=[{'label':c,'source_recordings':25,'training_participants':20,'testing_participants':5,'training_trials':counts['training',c],'testing_trials':counts['testing',c],'total_trials':counts['training',c]+counts['testing',c]} for c in CLASSES]
  source_rows=[{'source_member':r['source_member'],'participant':r['participant'],'label':r['label'],'bytes':r['bytes'],'sha256':r['source_sha256'],'source_rows':r['row_count'],'segments':r['segments_found'],'accepted_trials':r['accepted_trials']} for r in recordings]
  readme=render_readme(summary,split).encode();guide=import_guide().encode()
  config={'experiment':'IMU-only 36-class source-data experiment; NEW model required','nominal_frequency_hz':100,'window_size_ms':1500,'time_steps':150,'sensor_axis_count':16,'ordered_axes':CHANNELS,'raw_input_values':2400,'class_count':36,'processing':'raw/pass-through, retain time order','normalization':'Fit fresh scaler on training data only; export it; do not reuse the 3150-value 21-axis scaler or double-normalize.','model_starting_point':'Preserve existing LSTM32 -> LSTM16 -> last timestep -> Dense16ReLU hidden design; new Dense36 softmax; train from scratch. Exact deployability must be checked on the actual new export.','validation_warning':'A default random internal validation split can share training participants. Separate testing category is held out by participant.','live_testing_required':True}
  payloads={'README.md':readme,'IMPORT_GUIDE.md':guide,'preparation_summary.json':json_bytes(summary),'subject_split.json':json_bytes(split),'model_input_configuration.json':json_bytes(config),'trial_manifest.csv':dict_csv(manifest),'source_recordings.csv':dict_csv(source_rows),'class_counts.csv':dict_csv(classrows),'info.labels':json_bytes({'version':1,'files':info}),'source_audit.json':json_bytes(sa),'SOURCE_CITATION.txt':f'Faisal, Md. Ahasan Atick (2022). DU-ASL-DATA-GLOVE-DB. figshare. Dataset. {DOI}\nLicense: CC BY 4.0. https://creativecommons.org/licenses/by/4.0/\nDerivative changes: select 36 of 40 classes; remove 5 flex columns; reconstruct original 150-row trials; retimestamp to nominal 10 ms; add new participant split/manifests.\nNo author endorsement is implied.\n'.encode()}
  if (audit/'initial_threshold_check.json').exists():payloads['trial_boundary_audit_note.json']=(audit/'initial_threshold_check.json').read_bytes()
  if (audit/'source_receipt.json').exists():payloads['source_receipt.json']=(audit/'source_receipt.json').read_bytes()
  for f in ['audit_source.py','build_package.py']:payloads['tools/'+f]=Path(__file__).with_name(f).read_bytes()
  for name,data in payloads.items():put(z,name,data)
 # Independent output pass: decompress EVERY output CSV and verify its full
 # schema, times, numeric values, source hashes, labels and participant split.
 print('Independently checking every packaged trial...',flush=True)
 counts2=collections.Counter();subjects2=collections.defaultdict(set);fhash=collections.defaultdict(list)
 with zipfile.ZipFile(tmp) as z:
  names=z.namelist();assert len(names)==len(set(names)),'Duplicate ZIP member'
  data_names={n for n in names if n.startswith(('training/','testing/')) and n.endswith('.csv')}
  assert data_names=={m['output_file'] for m in manifest}
  imported=json.loads(z.read('info.labels'));assert len(imported['files'])==9000
  for i,m in enumerate(manifest,1):
   body=z.read(m['output_file']);assert hashlib.sha256(body).hexdigest()==m['output_csv_sha256']
   rd=csv.reader(io.StringIO(body.decode()));assert next(rd)==['timestamp']+CHANNELS
   rows=list(rd);assert len(rows)==150 and all(len(r)==17 for r in rows)
   assert [int(r[0]) for r in rows]==list(range(0,1500,10))
   tokens=[r[1:] for r in rows];assert text_hash(tokens)==m['feature_sha256_utf8_tokens']
   h=hashlib.sha256()
   for r in tokens:
    values=[float(v) for v in r];assert all(math.isfinite(v) for v in values);h.update(PACK.pack(*values))
   assert h.hexdigest()==m['feature_sha256_float32']
   counts2[m['category'],m['label']]+=1;subjects2[m['category']].add(m['participant']);fhash[h.hexdigest()].append((m['category'],m['output_file']))
   ii=imported['files'][i-1];assert ii['path']==m['output_file'] and ii['category']==m['category'] and ii['label']['label']==m['label'] and ii['metadata']['participant']==m['participant']
   if i%3000==0:print(f'Output validation {i}/9000 passed',flush=True)
  # Read non-data members too; ZipFile verifies each decompressed member CRC.
  for name in set(names)-data_names:z.read(name)
 assert counts2==counts and subjects2['training']==set(training) and subjects2['testing']==set(testing)
 assert not subjects2['training']&subjects2['testing'] and all(len(v)==1 for v in fhash.values())
 validation={'status':'PASS','csv_trials_checked':9000,'sensor_rows_checked':1350000,'sensor_values_checked':21600000,'all_files_150_rows_16_channels':True,'all_relative_timestamps_0_to_1490ms_step10':True,'all_source_imu_float32_values_match':True,'all_source_imu_value_strings_match':True,'all_signal_values_finite':True,'all_expected_labels_and_categories_match':True,'all_manifest_entries_match_csv_sha256':True,'all_zip_member_crcs_read_and_checked':True,'duplicate_zip_members':0,'exact_duplicate_float32_windows':0,'training_testing_participant_overlap':[],'training_trials':7200,'testing_trials':1800,'training_class_support':200,'testing_class_support':50,'model_training_performed':False,'live_test_performed':False,'elapsed_build_and_verify_seconds':round(time.monotonic()-start,2)}
 with zipfile.ZipFile(tmp,'a',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:put(z,'PACKAGE_VALIDATION.json',json_bytes(validation))
 with zipfile.ZipFile(tmp) as z:
  assert json.loads(z.read('PACKAGE_VALIDATION.json'))['status']=='PASS'
 tmp.replace(target)
 for name in ['README.md','IMPORT_GUIDE.md','preparation_summary.json','subject_split.json','class_counts.csv','trial_manifest.csv','model_input_configuration.json']:(out/name).write_bytes(payloads[name])
 (out/'PACKAGE_VALIDATION.json').write_bytes(json_bytes(validation))
 (out/'CSV_Wizard_Example.csv').write_bytes(first_preview[1])
 (out/'CSV_Wizard_Example_SOURCE.txt').write_text(f'Copy of existing package training sample: {first_preview[0]}\nUse to configure CSV Wizard, not as an extra training sample.\n')
 report={'zip_filename':target.name,'zip_bytes':target.stat().st_size,'zip_MiB':round(target.stat().st_size/1024**2,2),'zip_sha256':digest(target),'first_training_preview_source':first_preview[0],**validation}
 (out/'DOWNLOAD_CHECKSUM.json').write_bytes(json_bytes(report));(audit/'final_package_report.json').write_bytes(json_bytes(report))
 (out/'SHA256SUMS.txt').write_text(f'{report["zip_sha256"]}  {target.name}\n')
 print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
