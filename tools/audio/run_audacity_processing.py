#!/usr/bin/env python3
"""Real Audacity 3.7.3 effect processing; no Python/FFmpeg substitute denoising.
Run in a freshly opened, empty Audacity with mod-script-pipe and preferences:
Gain=6, Sensitivity=6, FreqSmoothing=3 under /Effects/NoiseReduction.
--profile-loaded is used ONLY when the documented preliminary profile pass has
already run in this same Audacity process (as in the first actual processing).
"""
from pathlib import Path
import argparse,json,subprocess,time
import numpy as np
import soundfile as sf
from audacity_pipe import AudacityPipe
from audio_workspace import WORK as W, ROOT
D=W/'.cache/analysis';I=W/'.cache/processed_sources';M=W/'processed_wav_masters'
I.mkdir(parents=True,exist_ok=True);M.mkdir(exist_ok=True)
plan=json.loads((W/'processing_plan.json').read_text())
noise_rows=json.loads((W/'noise_profile_sources.json').read_text())
noise_by_source={r['source']:r for r in noise_rows}
args=argparse.ArgumentParser();args.add_argument('--profile-loaded',action='store_true');args=args.parse_args()
commands=W/'audacity_processing_commands.jsonl'
if commands.exists():raise SystemExit('Refusing to overwrite a previous processing log. Use a new run directory.')
report={'application':'Audacity','version':'3.7.3 (Debian 3.7.3+dfsg-1)','identity_basis':'User-confirmed order, not automated transcription or independent native listening','noise_profile':'Composite of 0.30 s low-level room-noise windows from all 22 originals, high-pass filtered before profiling','effects':{'mono':'Audacity Stereo To Mono','highpass_hz':80,'highpass_rolloff_dB_per_octave':12,'noise_reduction_dB':6,'noise_sensitivity':6,'noise_frequency_smoothing_bands':3,'compressor':{'thresholdDb':-18,'makeupGainDb':0,'kneeWidthDb':6,'compressionRatio':2.5,'lookaheadMs':1,'attackMs':10,'releaseMs':120},'normalization_peak_dBFS':-2,'remove_dc_offset':True,'edge_fade_ms':10,'time_stretch_or_pitch_change':False},'source_results':[],'track_results':[],'status':'IN_PROGRESS'}
# Controlled preliminary comparison, before normalization or compression.
pre=D/'B_before_denoise.wav';post=D/'B_after_denoise.wav'
if pre.exists() and post.exists():
    x,sr=sf.read(pre);y,sr2=sf.read(post);aa=int(.2*sr);bb=int(.5*sr)
    db=lambda z:float(20*np.log10(np.sqrt(np.mean(z*z))+1e-12))
    report['preliminary_controlled_noise_check']={'source':'25-11-2026 02.37(2).mp3','window_s':[.2,.5],'before_highpass_only_dBFS':db(x[aa:bb]),'after_highpass_plus_noise_reduction_dBFS':db(y[aa:bb]),'change_dB':db(y[aa:bb])-db(x[aa:bb]),'no_loudness_normalization_at_this_check':True}
def save():
    (W/'audacity_processing_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
def rms_db(path,a,b):
    x,sr=sf.read(path);v=x[round(a*sr):round(b*sr)];return float(20*np.log10(np.sqrt(np.mean(v*v))+1e-12))
def quoted(p):return '"'+str(p)+'"'
with AudacityPipe(commands) as a:
    # Current project is the test B clip in the documented first run.
    # Remove it; no original or external file is changed.
    a.send('SelectAll:',check=False);a.send('RemoveTracks:',check=False)
    a.send('SetProject: Rate=48000')
    if not args.profile_loaded:
        a.send('Import2: Filename='+quoted(D/'representative_room_noise.wav'))
        a.send('SelectAll:');a.send('High-passFilter: FREQUENCY=80 ROLLOFF="dB12"')
        a.send('NoiseReduction:');a.send('SelectAll:');a.send('RemoveTracks:')
    for index,source in enumerate(sorted({r['original_source'] for r in plan}),1):
        t=time.monotonic();print('Processing source',index,'of 22:',source,flush=True)
        a.send('Import2: Filename='+quoted(W/'originals'/source));a.send('SelectAll:');a.send('StereoToMono:')
        a.send('SelectAll:');a.send('High-passFilter: FREQUENCY=80 ROLLOFF="dB12"')
        before=D/f'source_{index:02d}_before_denoise.wav';after=D/f'source_{index:02d}_after_denoise.wav'
        # Exports are QA references only; the live floating-point Audacity track
        # continues directly through all effects, without reimporting these exports.
        a.send('Export2: Filename='+quoted(before)+' NumChannels=1')
        a.send('NoiseReduction:')
        a.send('Export2: Filename='+quoted(after)+' NumChannels=1')
        a.send('Compressor: thresholdDb=-18 makeupGainDb=0 kneeWidthDb=6 compressionRatio=2.5 lookaheadMs=1 attackMs=10 releaseMs=120')
        a.send('SelectAll:');a.send('Normalize: PeakLevel=-2 ApplyVolume=1 RemoveDcOffset=1 StereoIndependent=0')
        intermediate=I/(source[:-4]+'.wav')
        a.send('Export2: Filename='+quoted(intermediate)+' NumChannels=1')
        a.send('SelectAll:');a.send('RemoveTracks:')
        nr=noise_by_source[source];lo=nr['start_s'];hi=nr['end_s'];db1=rms_db(before,lo,hi);db2=rms_db(after,lo,hi)
        report['source_results'].append({'source':source,'noise_measurement_window_s':[lo,hi],'noise_before_dBFS':db1,'noise_after_dBFS':db2,'noise_change_dB_before_any_normalization':db2-db1,'intermediate_wave':str(intermediate.relative_to(W)),'seconds':time.monotonic()-t});save()
    for row in plan:
        t=time.monotonic();track=row['track'];start=row['source_start_s'];end=row['source_end_s'];duration=end-start
        print(f"Exporting {track:04d}: {row['display']} ({row['source_label']})",flush=True)
        intermediate=I/(row['original_source'][:-4]+'.wav')
        a.send('Import2: Filename='+quoted(intermediate));a.send('SelectAll:')
        a.send(f'SelectTime: Start={start:.7f} End={end:.7f}');a.send('Trim:')
        a.send(f'SetClip: At={(start+end)/2:.7f} Start=0')
        a.send('SelectAll:');a.send('SetTrackStatus: Name='+quoted(f"{track:04d} {row['display']} [{row['source_label']}]"))
        a.send('Normalize: PeakLevel=-2 ApplyVolume=1 RemoveDcOffset=1 StereoIndependent=0')
        a.send('SelectTime: Start=0 End=0.01');a.send('FadeIn:')
        a.send(f'SelectTime: Start={duration-.01:.7f} End={duration:.7f}');a.send('FadeOut:');a.send('SelectAll:')
        out=M/f'{track:04d}.wav';a.send('Export2: Filename='+quoted(out)+' NumChannels=1')
        selection=a.send('GetInfo: Type=Selection Format=JSON')
        audio,sr=sf.read(out)
        assert sr==48000,(out,sr)
        assert audio.ndim==1,(out,audio.shape)
        assert abs(len(audio)/sr-duration)<2/sr,(out,len(audio)/sr,duration,selection)
        peak=float(20*np.log10(np.max(abs(audio))+1e-12));assert -2.02<peak<-1.98,(track,peak)
        report['track_results'].append({'track':track,'source_label':row['source_label'],'display':row['display'],'wav_relative_path':str(out.relative_to(W)),'duration_s':len(audio)/sr,'sample_rate':sr,'channels':1,'pcm_peak_dBFS':peak,'selection_response':selection,'seconds':time.monotonic()-t});save()
        # Leave the final inspected track visible for the application's UI evidence.
        if track!=35:a.send('SelectAll:');a.send('RemoveTracks:')
report['status']='PASS_AUDACITY_PROCESSING_35_TRACKS';save();print(report['status'],flush=True)
