"""Reproducible Persian TTS comparison and pronunciation proxy report."""
from __future__ import annotations
import argparse, json, os, re, time, unicodedata
from pathlib import Path

TEXT = ("سلام بچه‌ها! حالتون چطوره؟ خوش اومدین به اویکس‌شو. "
        "من پریسا هستم و امروز قراره با هم یه موضوع جالب و متفاوت رو بررسی کنیم. "
        "پس تا آخر ویدیو کنارم بمونین!")

def norm_fa(s: str) -> str:
    s=unicodedata.normalize("NFC",s).replace("ي","ی").replace("ك","ک")
    s=s.replace("‌"," ").lower()
    return " ".join(re.findall(r"[\u0600-\u06ff]+|\d+",s))

def edit_distance(a, b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        cur=[i]
        for j,y in enumerate(b,1):
            cur.append(min(cur[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
        prev=cur
    return prev[-1]

def wav_metrics(path: Path, generation_seconds: float | None, load_seconds: float = 0.0) -> dict:
    import numpy as np
    import soundfile as sf
    if not path.is_file() or path.stat().st_size < 1024:
        raise RuntimeError(f"Missing or invalid WAV: {path}")
    info=sf.info(str(path)); audio,sr=sf.read(str(path),dtype="float32")
    if sr!=24000 or audio.ndim!=1 or not np.isfinite(audio).all():
        raise RuntimeError(f"{path.name}: expected finite 24 kHz mono audio")
    peak=float(np.max(np.abs(audio))) if len(audio) else 0.0
    rms=float(np.sqrt(np.mean(audio*audio))) if len(audio) else 0.0
    if peak<0.005 or rms<0.0005: raise RuntimeError(f"{path.name}: silent or near-silent audio")
    duration=len(audio)/sr
    return {"file":path.name,"bytes":path.stat().st_size,"sample_rate":sr,
        "channels":info.channels,"subtype":info.subtype,"duration_seconds":round(duration,3),
        "model_load_seconds":round(load_seconds,3),
        "synthesis_seconds":round(generation_seconds,3) if generation_seconds is not None else None,
        "real_time_factor":round(duration/max(generation_seconds,1e-6),2) if generation_seconds is not None else None,
        "peak":round(peak,4),"rms":round(rms,4),"technical_validation":"passed"}

def asr_audit(paths: dict[str,Path], reference: str, cache_dir: Path) -> dict:
    try:
        from faster_whisper import WhisperModel
        t0=time.perf_counter()
        model=WhisperModel("tiny",device="cpu",compute_type="int8",download_root=str(cache_dir))
        load_seconds=time.perf_counter()-t0
        ref_words=norm_fa(reference).split()
        output={"engine":"Whisper tiny multilingual / faster-whisper CPU int8",
                "model_load_seconds":round(load_seconds,3),"items":{}}
        for name,path in paths.items():
            started=time.perf_counter()
            segments,_=model.transcribe(str(path),language="fa",beam_size=3,vad_filter=False)
            transcript=" ".join(seg.text.strip() for seg in segments).strip()
            hyp_words=norm_fa(transcript).split()
            wer=edit_distance(ref_words,hyp_words)/max(1,len(ref_words))
            ref_chars="".join(ref_words); hyp_chars="".join(hyp_words)
            cer=edit_distance(ref_chars,hyp_chars)/max(1,len(ref_chars))
            output["items"][name]={"transcript":transcript,"word_error_rate":round(wer,4),
                "character_error_rate":round(cer,4),"asr_seconds":round(time.perf_counter()-started,3)}
        output["warning"]="ASR WER/CER is an approximate intelligibility/pronunciation proxy, not human evaluation or a naturalness/MOS score."
        return output
    except Exception as exc:
        return {"status":"unavailable","error":str(exc),
                "warning":"No automatic pronunciation score is available; listen to the WAVs."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output-dir",required=True);p.add_argument("--tiny-model-dir",required=True)
    p.add_argument("--ava-model-id",default="xmanii/Ava-82M");p.add_argument("--asr-cache-dir",required=True)
    p.add_argument("--cilla-wav");p.add_argument("--cilla-seconds",type=float)
    a=p.parse_args()
    out=Path(a.output_dir);out.mkdir(parents=True,exist_ok=True)
    result={"test_text":TEXT,"models":{}}
    from parisa_tts import generate_parisa_narration
    tiny_path=out/"parisa-tiny-ava-v2.wav"
    os.environ["PARISA_TTS_MODEL_DIR"]=a.tiny_model_dir
    wall=time.perf_counter();tiny=generate_parisa_narration(TEXT,tiny_path,a.tiny_model_dir)
    tiny_wall=time.perf_counter()-wall
    tiny_metrics=wav_metrics(tiny_path,float(tiny.get("total_seconds",0)))
    tiny_metrics["wall_seconds_including_session_setup"]=round(tiny_wall,3)
    result["models"]["tiny_ava_v2"]={"status":"generated","license":"CC BY 4.0; commercial use with attribution",
        "voice":"Parisa speaker ID 0","wav":tiny_metrics,
        "pronunciation_frontend":{"diagnostic":"Persian G2P phoneme chunks","chunks":tiny.get("phonemes",[])},
        "required_attribution":"Powered by tiny-ava (Mehdi Allahyari / OncillaAI)"}
    from ava_tts import Ava
    try:
        from huggingface_hub import model_info
        ava_revision=model_info(a.ava_model_id).sha
    except Exception:
        ava_revision="not_resolved"
    ava_path=out/"parisa-ava-82m.wav"
    t0=time.perf_counter();ava=Ava.from_pretrained(a.ava_model_id);load=time.perf_counter()-t0
    t1=time.perf_counter();ava.save(TEXT,str(ava_path),speed=1.0);synth=time.perf_counter()-t1
    result["models"]["ava_82m"]={"status":"generated","license":"Apache-2.0",
        "voice":"single built-in Persian voice; not a user-approved Parisa identity",
        "model_id":a.ava_model_id,"resolved_revision":ava_revision,
        "wav":wav_metrics(ava_path,synth,load),
        "pronunciation_frontend":{"diagnostic":"Bundled Persian normalization, Homo-GE2PE G2P and pronunciation overrides",
        "note":"Public Ava API does not expose the final phoneme sequence."}}
    paths={"tiny_ava_v2":tiny_path,"ava_82m":ava_path}
    if a.cilla_wav and Path(a.cilla_wav).is_file():
        cp=Path(a.cilla_wav);paths["cilla_lite"]=cp
        result["models"]["cilla_lite"]={"status":"generated","license":"Commercial Pro/Max licence attested for this manual run",
            "voice":"female prompt voice1.wav","wav":wav_metrics(cp,a.cilla_seconds),
            "pronunciation_frontend":{"diagnostic":"Persian normalization and sentence-wise synthesis frontend"}}
    else:
        result["models"]["cilla_lite"]={"status":"blocked_by_license",
            "reason":"Cilla Lite v1 defaults to CC BY-NC 4.0. Commercial use is prohibited without a purchased Pro/Max licence; no licence was assumed, so weights were not downloaded or executed."}
    result["pronunciation_audit"]=asr_audit(paths,TEXT,Path(a.asr_cache_dir))
    (out/"comparison-report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    rows=["| Model | Status | Duration | Synthesis | RTF | WER | WAV |","|---|---|---:|---:|---:|---:|---|"]
    for name,m in result["models"].items():
        w=m.get("wav",{});asr=result["pronunciation_audit"].get("items",{}).get(name,{})
        rows.append(f"| {name} | {m['status']} | {w.get('duration_seconds','—')} s | {w.get('synthesis_seconds','—')} s | {w.get('real_time_factor','—')}× | {asr.get('word_error_rate','—')} | {w.get('file','—')} |")
    report=["# Parisa Persian TTS comparison","",f"**Identical test text:** {TEXT}","",*rows,"",
        "## Pronunciation audit","",
        "Whisper tiny multilingual provides a rough Persian back-transcription and WER/CER where available. This is only an intelligibility/pronunciation proxy, not a human score or naturalness/MOS measure.",
        "- tiny-ava: Persian G2P phoneme chunks are included in JSON.",
        "- Ava: bundled Persian G2P frontend is identified; public API does not expose final phoneme sequence.",
        "- Listen for exact words, ezafe, colloquial articulation, pauses, stress, pitch variation and warmth.",
        "- Cilla Lite is excluded unless a valid commercial Pro/Max licence and gated HF access are explicitly confirmed.",
        "",
        "No model is approved as Parisa's permanent voice by this CI report."]
    (out/"comparison-report.md").write_text("\n".join(report)+"\n",encoding="utf-8")
    print(json.dumps({"success":True,"models":result["models"],"pronunciation_audit":result["pronunciation_audit"]},ensure_ascii=False))
if __name__=="__main__": main()
