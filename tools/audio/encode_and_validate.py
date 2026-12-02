#!/usr/bin/env python3
from pathlib import Path
import json,subprocess,hashlib,csv,io
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from scipy.ndimage import gaussian_filter1d
from audio_workspace import WORK as W, ROOT
O=W/'card_ready';SD=O/'mp3';SD.mkdir(parents=True,exist_ok=True)
plan=json.loads((W/'processing_plan.json').read_text());proc=json.loads((W/'audacity_processing_report.json').read_text());assert proc['status']=='PASS_AUDACITY_PROCESSING_35_TRACKS'
def db(v):return float(20*np.log10(max(float(v),1e-12)))
def decode(p):
    raw=subprocess.run(['ffmpeg','-v','error','-i',str(p),'-ac','1','-ar','48000','-f','f32le','pipe:1'],capture_output=True,check=True).stdout
    return np.frombuffer(raw,dtype='<f4').copy()
def envelope(x):
    n=len(x)//480;f=x[:n*480].reshape(n,480);return gaussian_filter1d(np.sqrt(np.mean(f*f,axis=1)+1e-14),1)
sources={};rows=[];issues=[]
for p in (W/'originals').glob('*.mp3'):sources[p.name]=decode(p)
for r in plan:
    num=r['track'];master=W/'processed_wav_masters'/f'{num:04d}.wav';out=SD/f'{num:04d}.mp3'
    command=['ffmpeg','-n','-v','error','-i',str(master),'-map_metadata','-1','-ac','1','-ar','44100','-c:a','libmp3lame','-b:a','128k','-write_xing','0','-id3v2_version','0','-write_id3v1','0',str(out)]
    subprocess.run(command,capture_output=True,check=True)
    probe=json.loads(subprocess.run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(out)],capture_output=True,text=True,check=True).stdout)
    streams=[s for s in probe['streams'] if s['codec_type']=='audio'];assert len(streams)==1
    s=streams[0];assert s['codec_name']=='mp3' and s['channels']==1 and int(s['sample_rate'])==44100 and int(s['bit_rate'])==128000,(out,s)
    # Decode every final file completely; fail on any decoder-reported error.
    dec=subprocess.run(['ffmpeg','-v','error','-err_detect','explode','-i',str(out),'-f','null','-'],capture_output=True,text=True)
    assert dec.returncode==0 and not dec.stderr.strip(),(out,dec.stderr)
    y=decode(out);x,sr=sf.read(master);assert sr==48000
    truepk=db(np.max(abs(resample_poly(y,4,1))))
    samplepk=db(np.max(abs(y)));duration=float(probe['format']['duration'])
    if truepk>-1.0:issues.append({'track':num,'issue':'TRUE_PEAK_ABOVE_MINUS_1_DBTP','true_peak_dBTP':truepk})
    assert .45<duration<12,(out,duration)
    orig=sources[r['original_source']][r['source_start_sample']:r['source_end_sample']]
    a=envelope(orig);b=envelope(x);n=min(len(a),len(b));corr=float(np.corrcoef(a[:n],b[:n])[0,1]);assert corr>.75,(num,corr)
    row={**r,'file_bytes':out.stat().st_size,'mp3_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'wav_sha256':hashlib.sha256(master.read_bytes()).hexdigest(),'mp3_duration_s':duration,'wav_duration_s':len(x)/sr,'codec':'MPEG-1 Layer III (MP3)','sample_rate_hz':44100,'channels':1,'bit_rate_bps':128000,'pcm_peak_target_dBFS':-2,'decoded_mp3_sample_peak_dBFS':samplepk,'approx_true_peak_4x_dBTP':truepk,'complete_decode':'PASS','source_to_processed_10ms_envelope_correlation':corr,'no_id3_tags':not bool(probe['format'].get('tags',{}))}
    assert row['no_id3_tags'],row
    rows.append(row);print(f"{num:04d} {r['display']}: {duration:.3f} s, true peak {truepk:.2f} dBTP, envelope r={corr:.3f}",flush=True)
expected={f'{i:04d}.mp3' for i in range(1,36)};assert {p.name for p in SD.iterdir()}==expected
# Recheck the copied source files against the retained source identities.
source_rows=json.loads((ROOT/'audio/processing/source_inventory.json').read_text())
for source in source_rows:
    path=W/'originals'/source['source']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==source['sha256'],path
noise_changes=[r['noise_change_dB_before_any_normalization'] for r in proc['source_results']]
report={'status':'PASS' if not issues else 'NEEDS_HEADROOM_ADJUSTMENT','expected_tracks':35,'valid_mp3_tracks':len(rows),'extra_or_missing_files':[],'silent_v_has_no_track':True,'identity_basis':'User-confirmed original recording order and K–Y sequence. Automated transcription was rejected as unreliable.','independent_native_speaker_listening_validation':False,'hardware_playback_tested_by_assistant':False,'synthetic_or_replacement_speech_created':False,'audacity_processing':'PASS_AUDACITY_PROCESSING_35_TRACKS','noise_check_before_normalization':{'windows':len(noise_changes),'median_change_dB':float(np.median(noise_changes)),'min_change_dB':float(min(noise_changes)),'max_change_dB':float(max(noise_changes)),'not_a_perceived_snr_or_hardware_loudness_measurement':True},'all_mp3_files_fully_decoded':True,'all_final_mp3_true_peaks_at_or_below_minus_1_dBTP':not issues,'mp3_true_peak_measurement':'4x scipy resample_poly approximation, not a certified BS.1770 hardware measurement','max_duration_s':max(r['mp3_duration_s'] for r in rows),'min_duration_s':min(r['mp3_duration_s'] for r in rows),'source_originals_unchanged':True,'source_zip_md5':'3d288ffa50ab7701cf3cd089e472b3fd','issues':issues,'tracks':rows}
(W/'final_audio_qa.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print('STATUS',report['status'],'35/35 MP3, copied source identities verified; max duration:',report['max_duration_s'])
print('NOISE CHECK',report['noise_check_before_normalization'])
if issues:print('HEADROOM ISSUES',issues)
raise SystemExit(0 if not issues else 2)
