#!/usr/bin/env python3
"""Prepare a provenance-preserving, user-confirmed split plan and noise sample.
FFmpeg is used only to decode for signal analysis / encode final MP3, not denoise.
Actual denoising, filtering, compression, trimming and normalization are in Audacity.
"""
from pathlib import Path
import csv,json,subprocess,hashlib
import numpy as np
import soundfile as sf
from scipy.ndimage import binary_closing
from scipy.signal import butter,sosfilt
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from audio_workspace import WORK as W, ROOT
SR=48000
D=W/'.cache/analysis';D.mkdir(parents=True,exist_ok=True)
conf=json.loads((W/'user_confirmed_sequence.json').read_text())
manifest=list(csv.DictReader((ROOT/'docs/audio_manifest.csv').open(encoding='utf-8-sig',newline='')))
assert len(manifest)==35
files=list((W/'originals').glob('*.mp3'));assert len(files)==22
signals={};noises=[];noise_records=[];bounds={};inventories=[]
shorts=sorted([p for p in files if p.name!=conf['long_file']])
fig,axes=plt.subplots(7,3,figsize=(18,18))
for i,p in enumerate(shorts+[W/'originals'/conf['long_file']]):
    raw=subprocess.run(['ffmpeg','-v','error','-i',str(p),'-ac','1','-ar',str(SR),'-f','f32le','pipe:1'],capture_output=True,check=True).stdout
    x=np.frombuffer(raw,dtype='<f4').copy();signals[p.name]=x
    filtered=sosfilt(butter(2,80,fs=SR,btype='highpass',output='sos'),x)
    hop=480;n=len(x)//hop;frames=filtered[:n*hop].reshape(n,hop);db=20*np.log10(np.sqrt((frames*frames).mean(axis=1))+1e-12)
    # Quiet representative 0.30 s, excluding digital silence and file edges.
    candidates=[]
    for j in range(8,n-38):
        v=db[j:j+30]
        if np.median(v)>-70:
            candidates.append((float(np.percentile(v,95)),j))
    score,j=min(candidates);a=j*.01;b=(j+30)*.01
    noises.append(x[int(a*SR):int(b*SR)])
    noise_records.append({'source':p.name,'start_s':a,'end_s':b,'p95_filtered_10ms_rms_dBFS':score})
    # Conservative activity boundary estimate; review plot before use.
    threshold=max(-40,min(-33,float(np.percentile(db,10))+14))
    mask=binary_closing(db>threshold,structure=np.ones(7))
    ed=np.diff(np.r_[False,mask,False].astype(int));starts=np.where(ed==1)[0];ends=np.where(ed==-1)[0]
    components=[(aa,bb) for aa,bb in zip(starts,ends) if bb-aa>=8]
    assert components,p.name
    a=max(0,components[0][0]*.01-.18);b=min(len(x)/SR,components[-1][1]*.01+.24)
    bounds[p.name]=[round(a,4),round(b,4)]
    inventories.append({'source':p.name,'decoded_samples':len(x),'duration_s':len(x)/SR,'float_peak_dBFS':float(20*np.log10(np.max(abs(x))+1e-12)),'raw_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'candidate_speech_crop_s':[a,b]})
    if i<21:
        ax=axes.flat[i];ax.plot(np.arange(len(x))[::96]/SR,x[::96],lw=.7);ax.axvline(a,c='#0d9488');ax.axvline(b,c='#0d9488');ax.set_title(p.stem,fontsize=10);ax.set_ylim(-1.7,1.7);ax.grid(alpha=.15)
fig.suptitle('Original recordings: conservative utterance crops (green) — signal review, not linguistic validation',fontsize=15)
fig.tight_layout(rect=[0,0,1,.98]);fig.savefig(W/'short_clip_crop_review.png',dpi=120);plt.close(fig)
# User-confirmed K..Y sequence. Boundaries are inside the observed inter-item pauses;
# the very short, low-level event near 22.56 s is an end-of-recording artifact, not a 15th letter.
long_ranges=[(.62,1.86),(2.22,3.55),(3.55,4.94),(5.30,6.70),(7.00,8.22),(8.55,9.64),(10.06,11.02),(11.52,12.80),(13.02,14.25),(14.57,15.77),(16.28,17.48),(17.97,19.04),(19.51,20.67),(21.00,22.01)]
assert len(long_ranges)==len(conf['long_letter_order'])==14
long=signals[conf['long_file']]
fig,axes=plt.subplots(7,2,figsize=(14,14))
for ax,letter,(a,b) in zip(axes.flat,conf['long_letter_order'],long_ranges):
    aa=int(a*SR);bb=int(b*SR);xx=long[aa:bb];ax.plot(np.arange(aa,bb,96)/SR,xx[::96],lw=.7);ax.set_title(f'{letter}: {a:.2f}–{b:.2f} s');ax.axvline(a+.04,c='gray',alpha=.3);ax.axvline(b-.04,c='gray',alpha=.3);ax.set_ylim(-1.15,1.15);ax.grid(alpha=.2)
fig.suptitle('K–Y splits: user-confirmed order; boundaries chosen from waveform pauses',fontsize=14);fig.tight_layout(rect=[0,0,1,.98]);fig.savefig(W/'long_clip_split_detail.png',dpi=120);plt.close(fig)
letter_sources=['25-11-2026 02.37.mp3']+[f'25-11-2026 02.37({i}).mp3' for i in range(2,8)]+['25-11-2026 02.38.mp3']+[f'25-11-2026 02.38({i}).mp3' for i in range(2,5)]
assert len(letter_sources)==11
assignment={}
for letter,source in zip(conf['short_letter_order'],letter_sources):assignment[letter]=(source,*bounds[source])
for letter,(a,b) in zip(conf['long_letter_order'],long_ranges):assignment[letter]=(conf['long_file'],a,b)
# Visual review showed isolated handling/breath events well before the utterance
# in A and 'sorry'. Retain generous pre/post margins around the main speech.
bounds['25-11-2026 02.37.mp3']=[0.99,1.90]
bounds['25-11-2026 02.33.mp3']=[1.02,2.44]
assignment['A']=('25-11-2026 02.37.mp3',*bounds['25-11-2026 02.37.mp3'])
word_sources=dict(zip(conf['expression_source_labels_in_timestamp_order'],conf['expression_timestamp_files']))
plan=[]
for row in manifest:
    track=int(row['Track']);label=row['Source label'];display=row['Display / recording prompt']
    source,a,b=assignment[display] if track<=25 else (word_sources[label],*bounds[word_sources[label]])
    plan.append({'track':track,'relative_path':row['Relative path'],'source_label':label,'display':display,'entry_type':row['Entry type'],'original_source':source,'source_start_s':a,'source_end_s':b,'source_start_sample':round(a*SR),'source_end_sample':round(b*SR),'identity_basis':'User-confirmed chronological recording sequence','language_listening_validation':'Not independently certified','source_sha256':hashlib.sha256((W/'originals'/source).read_bytes()).hexdigest()})
(W/'processing_plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2))
(W/'noise_profile_sources.json').write_text(json.dumps(noise_records,ensure_ascii=False,indent=2))
(W/'source_analysis.json').write_text(json.dumps(inventories,ensure_ascii=False,indent=2))
# This is a noise-only intermediate, not generated or replacement speech.
sf.write(D/'representative_room_noise.wav',np.concatenate(noises),SR,subtype='FLOAT')
print('Prepared',len(plan),'tracks from',len(files),'recordings, of which 14 split from K–Y.')
for r in plan:print(f"{r['track']:04d}",r['source_label'],r['display'],r['original_source'],f"{r['source_start_s']:.2f}–{r['source_end_s']:.2f}")
print('Noise profile windows range:',min(r['p95_filtered_10ms_rms_dBFS'] for r in noise_records),max(r['p95_filtered_10ms_rms_dBFS'] for r in noise_records))
