"""Reproduce the standalone IMU36 limited LIVE demonstration review.
Python3 standard library only. Run this file from any directory; source logs
and explicit user annotations live beside it. Does not edit firmware, cloud,
formal manuscript, or the existing ChapterFour evidence workbook.
"""
from pathlib import Path
from decimal import Decimal
from collections import Counter
import csv,hashlib,json,re,statistics
P=Path(__file__).resolve().parent
ANN=json.loads((P/'annotations.json').read_text())
LABELS='a b c d e f g good goodbye h hello hungry i j k l m me n no o p please q r s sorry t u v w x y yes you z'.split()
TIMES=['run_wall_ms','sdk_dsp_ms','sdk_nn_ms','request_to_arm_ms','arm_to_settle_done_ms','settle_done_to_first_ms','window_span_ms','request_to_first_ms','request_to_model_done_ms','request_to_display_done_ms']
fields=lambda line:dict(re.findall(r'(\w+)=([^\s]+)',line))
sha=lambda raw:hashlib.sha256(raw).hexdigest()
all_occurrences=[];sources=[];partials=[]
for config in ANN['sources']:
    source=P/'source_logs'/config['file'];raw=source.read_bytes();assert sha(raw)==config['sha256'];text=raw.decode()
    heads=list(re.finditer(r'^\[LIVE IMU36\][^\n]+',text,re.M));windows=[fields(m[0]) for m in re.finditer(r'^\[WINDOW\][^\n]+',text,re.M)]
    assert len(heads)==len(windows)==config['complete_records']
    segment=1;previous=None;source_rows=[]
    for i,h in enumerate(heads):
        end=heads[i+1].start() if i+1<len(heads) else len(text);chunk=text[h.start():end];lines=chunk.splitlines();head=fields(lines[0]);run=int(head['run'])
        if previous is not None and run<=previous:segment+=1
        previous=run
        timing=fields(next(x for x in lines if x.startswith('[TIMING]')));check=fields(next(x for x in lines if x.startswith('[CHECK]')));live={}
        for line in lines:
            if line.startswith('[LIVE TIMING]'):live.update(fields(line))
        scores={key:float(value) for key,value in re.findall(r'^  (\w+)=(\d+\.\d+)$',chunk,re.M)}
        assert list(scores)==LABELS and max(scores,key=scores.get)==head['label']
        assert abs(float(head['score'].rstrip('%'))-100*scores[head['label']])<.006
        w=windows[i];assert w['rows']=='150' and w['span_ms']==w['expected_span_ms']=='1490.000'
        assert abs(sum(Decimal(live[k]) for k in ['request_to_arm_ms','arm_to_settle_done_ms','settle_done_to_first_ms'])-Decimal(live['request_to_first_ms']))<Decimal('.002')
        payload={'head':head,'timing':timing,'check':check,'live_timing':live,'window':w,'scores':scores}
        fingerprint=sha(json.dumps(payload,sort_keys=True,separators=(',',':')).encode())
        target=None;phase='unlabelled_capture'
        if config['alias']=='hello':
            if run<=6:phase='practice_reference_mismatch'
            elif 7<=run<=11:target='hello';phase='post_familiarization_HELLO'
        elif config['alias']=='q':target='q';phase='planned_Q_first5' if run<=5 else 'additional_Q_capture'
        elif config['alias']=='mixed' and segment==1:
            target=ANN['mixed_pre_reset_intended_labels'].get(str(run))
            if target:phase='user_confirmed_'+target.upper()
        row={'capture_id':f"{config['alias']}_s{segment}_r{run:02d}",'source_file':config['file'],'source_line':text.count('\n',0,h.start())+1,'segment_in_file':segment,'run':run,'phase':phase,'intended_label':target,'predicted_label':head['label'],'correct':head['label']==target if target else None,'model_score_percent':float(head['score'].rstrip('%')),'samples':150,**{k:float(v) for k,v in timing.items()},**{k:float(v) for k,v in live.items()},'input_fnv1a':check['input_fnv1a'],'output_fnv1a':check['output_fnv1a'],'heap_before':int(check['heap_before']),'heap_after':int(check['heap_after']),'min_heap':int(check['min_heap']),'payload_sha256':fingerprint,'occurrences':1,'all36scores':scores}
        all_occurrences.append(row);source_rows.append(row)
    prefix=text[:heads[0].start()]
    tail=[line for line in prefix.splitlines() if re.fullmatch(r'  \w+=\d+\.\d+',line)]
    if tail:partials.append({'source':config['file'],'score_lines':tail,'counted_as_complete_capture':False,'assigned_a_run_or_intended_label':False})
    faults=re.findall(r'^\[(?:DATA/TIMING FAULT|ACQUISITION FAULT|INFERENCE ERROR|DATA FAULT|MODEL ERROR)\][^\n]*',text,re.M);assert not faults
    sources.append({'file':config['file'],'bytes':len(raw),'sha256':sha(raw),'complete_records':len(source_rows),'segments':segment,'fault_lines':faults})
unique={};duplicates=[]
for row in all_occurrences:
    key=row['payload_sha256']
    if key in unique:
        original=unique[key];original['occurrences']+=1
        duplicates.append({'source_file':row['source_file'],'segment':row['segment_in_file'],'run':row['run'],'duplicate_of_capture_id':original['capture_id'],'verified_same_all36scores_hashes_timings_window_heap':True})
    else:unique[key]=row
rows=list(unique.values())
assert len(all_occurrences)==39 and len(rows)==33 and len(duplicates)==6
assert all(d['source_file']=='testing for yes and z.txt' and d['segment']==2 for d in duplicates)
assert len(partials)==1 and len(partials[0]['score_lines'])==5

def stats(group):
    return {'n':len(group),**{k:{'mean':float(sum(Decimal(str(r[k])) for r in group)/len(group)),'median':statistics.median(r[k] for r in group),'min':min(r[k] for r in group),'max':max(r[k] for r in group)} for k in TIMES}}
blocks={
 'HELLO_post_familiarization':[r for r in rows if r['phase']=='post_familiarization_HELLO'],
 'Q_planned_first5':[r for r in rows if r['phase']=='planned_Q_first5'],
 'Q_additional':[r for r in rows if r['phase']=='additional_Q_capture'],
 'Q_all6':[r for r in rows if r['intended_label']=='q'],
 'YES_confirmed':[r for r in rows if r['intended_label']=='yes'],
 'Y_confirmed':[r for r in rows if r['intended_label']=='y'],
 'Z_confirmed':[r for r in rows if r['intended_label']=='z']
}
expected={'HELLO_post_familiarization':(5,5),'Q_planned_first5':(5,4),'Q_additional':(1,1),'Q_all6':(6,5),'YES_confirmed':(3,3),'Y_confirmed':(7,7),'Z_confirmed':(1,1)}
block_summaries=[]
for name,group in blocks.items():
    n,correct=expected[name];assert len(group)==n and sum(r['correct'] for r in group)==correct
    block_summaries.append({'block':name,'n':n,'correct':correct,'incorrect':n-correct,'capture_ids':';'.join(r['capture_id'] for r in group),'classifier_mean_ms':stats(group)['run_wall_ms']['mean'],'request_to_display_mean_ms':stats(group)['request_to_display_done_ms']['mean'],'overlaps_another_summary_row':name in ['Q_planned_first5','Q_additional','Q_all6']})
scorable=[r for r in rows if r['correct'] is not None];unscored=[r for r in rows if r['correct'] is None]
assert len(scorable)==22 and len(unscored)==11 and sum(r['correct'] is False for r in scorable)==1
assert [(r['source_file'],r['run']) for r in rows if r['correct'] is False]==[('testingQ.txt',2)]
assert len([r for r in unscored if r['phase']=='practice_reference_mismatch'])==6
assert len([r for r in unscored if r['phase']=='unlabelled_capture'])==5
all_stats=stats(rows)
manifest={
 'scope':'Standalone review of supplied IMU36 limited live demonstration logs, not an edit of the formal manuscript/workbook',
 'sources':sources,'raw_complete_record_occurrences':len(all_occurrences),'unique_complete_records':len(rows),'exact_duplicate_occurrences_excluded':duplicates,'partial_leading_tail':partials,
 'confirmed_target_records':len(scorable),'practice_or_unlabelled_records_not_scored':len(unscored),'no_pooled_or_all36_accuracy_calculated':True,
 'all33_valid_captures_included_for_timing_even_if_practice_wrong_or_unlabelled':True,'all36score_tables_checked':True,'no_confidence_threshold_or_rejection_applied':True,
 'timing_all33_ms':all_stats,'blocks':block_summaries,
 'runtime_evidence':'Q log and post-reset combined log report project1169448,36labels,16axes,150samples,2400inputs,10msinterval,CPU240MHz,ESP_NN1,baselinebuild,main.cppsize-optimizationmacro',
 'ROM_banner_is_not_a_test_date':True,'test_dates_not_reconstructed':True,'audio_OFF_no_speech_latency':True,'no_sign_onset_instrumentation':True,'gesture_labels_user_confirmed_not_video_verified':True,
 'formal_report_workbook_firmware_model_settings_changed':False
}
(P/'source_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
cols=[k for k in rows[0] if k!='all36scores']
with (P/'trial_results.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows({k:r[k] for k in cols} for r in rows)
with (P/'block_summary.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(block_summaries[0]));w.writeheader();w.writerows(block_summaries)
with (P/'timing_summary.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['group','n','metric','mean_ms','median_ms','min_ms','max_ms']);w.writeheader()
    for name,group in [('all_33_unique',rows),*blocks.items()]:
        st=stats(group)
        for key in TIMES:w.writerow({'group':name,'n':len(group),'metric':key,'mean_ms':st[key]['mean'],'median_ms':st[key]['median'],'min_ms':st[key]['min'],'max_ms':st[key]['max']})
review=f'''# IMU36 — limited live demonstration results

## 1. What the supplied records support

The current 36-class IMU-only glove produced live outputs consistent with the user-confirmed or declared test labels **HELLO, YES, Q, Y and Z** in the small blocks below. All **36 model outputs remained active**; no confidence rejection, idle/wear detector or vocabulary reduction was used.

| Target / block | Correct / captures | Interpretation |
|---|---:|---|
| HELLO, initial log runs 7–11 | **5/5** | Post-familiarization/reference-gesture demonstration; earlier six practice captures retained separately |
| Q, planned first five | **4/5** | Run 2 incorrectly predicted NO at a model score of 81.64% |
| Q, additional sixth capture | **1/1** | Additional Q success; does not replace the planned-block error |
| Q, all six logged | **5/6** | Includes the same planned five plus the extra capture; do not add this row to the previous two |
| YES, combined log pre-reset runs 28–30 | **3/3** | User confirmed these were YES attempts; model scores 99.22% each |
| Y, combined log pre-reset runs 31–37 | **7/7** | User confirmed letter Y, not Z; model scores 15.62–19.14% |
| Z, combined log pre-reset run 25 | **1/1** | One user-confirmed Z attempt; model score 47.27%; repeatability is not established by n=1 |

These are **observed small, selected-class blocks**, not an unbiased or participant-independent evaluation of all 36 classes. Their protocols differ: HELLO followed familiarization; Q had a requested five-attempt block and an extra capture; the other blocks were exploratory tests supplied afterward. **No pooled overall accuracy percentage is reported.** Model-score percentages are not recognition accuracy.

Under the agreed argmax-only method, the Y and Z outputs remain correct against their user-confirmed labels despite lower scores. No low-score correct case or high-score error has been filtered away. Ground truth is the user's explicit confirmation, not independent video verification.

## 2. Measured processing and workflow timing

**33 complete, deduplicated live capture records** are available across the three supplied logs. Every complete record reports 150 samples and a 1,490 ms first-to-last span (149 intervals at nominal 100 Hz). No acquisition/inference fault is present in these supplied complete records.

| Metric, all 33 unique valid captures | Mean | Range |
|---|---:|---:|
| Classifier wall time | **{all_stats['run_wall_ms']['mean']:.3f} ms** | {all_stats['run_wall_ms']['min']:.3f}–{all_stats['run_wall_ms']['max']:.3f} ms |
| SDK DSP time | {all_stats['sdk_dsp_ms']['mean']:.3f} ms | {all_stats['sdk_dsp_ms']['min']:.3f}–{all_stats['sdk_dsp_ms']['max']:.3f} ms |
| SDK neural-network time | {all_stats['sdk_nn_ms']['mean']:.3f} ms | {all_stats['sdk_nn_ms']['min']:.3f}–{all_stats['sdk_nn_ms']['max']:.3f} ms |
| Capture request → prediction completed | **{all_stats['request_to_model_done_ms']['mean']/1000:.3f} s** | {all_stats['request_to_model_done_ms']['min']/1000:.3f}–{all_stats['request_to_model_done_ms']['max']/1000:.3f} s |
| Capture request → OLED result completed | **{all_stats['request_to_display_done_ms']['mean']/1000:.3f} s** | {all_stats['request_to_display_done_ms']['min']/1000:.3f}–{all_stats['request_to_display_done_ms']['max']/1000:.3f} s |

Timing includes all 33 complete valid windows, **including practice, incorrect and unlabelled captures**. It is not filtered to successful recognitions. Classifier wall time surrounds the classifier call; application OLED/serial work is outside that interval. Request-to-display includes capture, settling, UI and workflow overhead. These nested metrics must not be added together as separate stages.

The logs report CPU 240 MHz and ESP_NN=1. The Q log and the combined log after reset identify the **baseline configuration** with a main.cpp size-optimization macro (usually -Os), not the optional O3 experiment. This does not prove every operator uses an optimized kernel. The earlier 3,263 ms Studio figure was a reference estimate, not the measured glove baseline.

**Audio was OFF.** Physical sign onset was not instrumented. These records therefore do not establish sign-onset-to-speech latency, Yoruba speech correctness, automatic sign segmentation or wear/idle detection. Short heap snapshots are not a long-duration leak or peak-RAM test.

## 3. Accounting for every supplied record

- Initial HELLO-session log: 11 complete records. Runs 1–6 were user-confirmed practice/reference-gesture mismatch; runs 7–11 were user-confirmed reference HELLO.
- Q log: 6 complete records. First five form the requested block; the sixth is additional.
- Combined log: 22 complete record occurrences. Its pre-reset runs 22–37 add **16 new** captures; its post-reset Q runs 1–6 exactly repeat the six Q records already supplied.
- Total: **39 complete occurrences, 33 unique complete records**, after excluding only the six exact duplicated occurrences. Duplicate checks use the full recorded payload: run, all 36 scores, input/output hashes, timing, window and heap fields—not the predicted label or output hash alone.
- The combined log begins with five score lines from an incomplete, unattributed leading tail. No missing header, run number, true label or extra count has been invented for it.
- Of the 33 unique captures, 22 have user-confirmed/declared target labels used in the block tables. Eleven remain unscored: six known practice/reference-mismatch captures and five later mixed captures whose intended labels were not supplied (pre-reset run 22 predicts H; runs 23, 24, 26 and 27 predict HELLO). These observations remain in `trial_results.csv`; they are neither silently removed nor counted as correct by assuming predictions are truth.
- The ESP32 ROM banner's July 2019 string is **not** the test date. No actual collection date is inferred from it.

The logs demonstrate a limited prototype result, not a completed full-vocabulary or Yoruba/audio validation. The separately audited offline INT8 Test remains **696/1,800 = 38.67%**; selected live demonstrations do not replace it or resolve the deployment-page accuracy discrepancy.

## 4. Suitable concise wording for the write-up

> A limited live demonstration was conducted using the 36-output IMU-only classifier. Following familiarization with the reference gesture, HELLO was correctly classified in five observed captures. The planned five-capture Q block produced four correct predictions, with one further correct Q prediction recorded separately. User-confirmed exploratory blocks produced three correct YES predictions, seven correct Y predictions and one correct Z prediction. Across 33 complete, deduplicated live capture records, mean classifier wall time was {all_stats['run_wall_ms']['mean']:.3f} ms and mean capture-request-to-display time was {all_stats['request_to_display_done_ms']['mean']/1000:.3f} s. These selected, small-sample observations demonstrate limited live operation rather than general 36-class accuracy. Audio was disabled and speech latency was not evaluated.

This is a **standalone evidence review**. The formal report manuscript, original evidence workbook, firmware, model, scaler, class vocabulary, threshold and cloud dataset were **not edited**. No further gesture trials are required to complete this review.

## 5. Files and reproducibility

- `trial_results.csv`: all 33 unique complete capture records, target/phase/correctness fields, timings, source locations and payload fingerprints; unknown correctness is blank.
- `block_summary.csv`: block-level counts and timings. Q summary rows overlap and are explicitly marked; do not sum them.
- `timing_summary.csv`: all-window and per-block timing summaries.
- `source_manifest.json`: input hashes, duplicate accounting, incomplete-tail record and limits.
- `annotations.json`: explicit user confirmations and target provenance.
- `source_logs/`: byte-identical copies of the three supplied files, retaining practice, errors, unknown cases and duplicated occurrences.
- `reproduce_analysis.py`: standard-library Python script. Run `python reproduce_analysis.py` in this folder to regenerate the review and audit outputs. No board, model SDK or internet access is required.
'''
(P/'RESULTS.md').write_text(review)
print(json.dumps({'audit':'PASS','complete_occurrences':39,'unique_complete_captures':33,'duplicate_Q_occurrences':6,'labelled_records':22,'practice_or_unlabelled':11,'block_counts':{name:f"{sum(r['correct'] for r in group)}/{len(group)}" for name,group in blocks.items()},'classifier_mean_ms':all_stats['run_wall_ms']['mean'],'request_to_display_mean_ms':all_stats['request_to_display_done_ms']['mean'],'formal_report_workbook_changed':False},indent=2))
