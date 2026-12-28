"""Generate identical Persian test narration with tiny-ava v2 and Ava-82M."""
from __future__ import annotations
import argparse, json, os, re, time
from pathlib import Path

TEXT = ("سلام بچه‌ها! حالتون چطوره؟ خوش اومدین به اویکس‌شو. "
        "من پریسا هستم و امروز قراره با هم یه موضوع جالب و متفاوت رو بررسی کنیم. "
        "پس تا آخر ویدیو کنارم بمونین!")

def wav_metrics(path: Path, generation_seconds: float, load_seconds: float = 0.0) -> dict:
    import numpy as np
    import soundfile as sf
    if not path.is_file() or path.stat().st_size < 1024:
        raise RuntimeError(f"Missing or invalid WAV: {path}")
    info = sf.info(str(path))
    audio, sr = sf.read(str(path), dtype="float32")
    if sr != 24000 or audio.ndim != 1 or not np.isfinite(audio).all():
        raise RuntimeError(f"{path.name}: expected finite 24 kHz mono audio")
    peak = float(np.max(np.abs(audio))) if len(audio) else 0.0
    rms = float(np.sqrt(np.mean(audio * audio))) if len(audio) else 0.0
    if peak < 0.005 or rms < 0.0005:
        raise RuntimeError(f"{path.name}: silent or near-silent audio")
    duration = len(audio) / sr
    return {"file":path.name,"bytes":path.stat().st_size,"sample_rate":sr,
            "channels":info.channels,"subtype":info.subtype,
            "duration_seconds":round(duration,3),"model_load_seconds":round(load_seconds,3),
            "synthesis_seconds":round(generation_seconds,3),
            "real_time_factor":round(duration/max(generation_seconds,1e-6),2),
            "peak":round(peak,4),"rms":round(rms,4),"technical_validation":"passed"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output-dir",required=True)
    p.add_argument("--tiny-model-dir",required=True)
    p.add_argument("--ava-model-dir",required=True)
    p.add_argument("--cilla-wav")
    a=p.parse_args()
    out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
    result={"test_text":TEXT,"models":{},"pronunciation_review":{
        "automatic_audio_to_text_scoring":"not_run","human_listening_required":True,
        "note":"WAV integrity and frontend diagnostics do not prove spoken-word correctness; human listening is required."}}
    from parisa_tts import generate_parisa_narration
    tiny_path=out/"parisa-tiny-ava-v2.wav"
    os.environ["PARISA_TTS_MODEL_DIR"]=a.tiny_model_dir
    wall=time.perf_counter()
    tiny=generate_parisa_narration(TEXT,tiny_path,a.tiny_model_dir)
    tiny_wall=time.perf_counter()-wall
    tiny_wav=wav_metrics(tiny_path,float(tiny.get("tts_seconds",tiny.get("total_seconds",0))))
    result["models"]["tiny_ava_v2"]={"status":"generated","license":"CC BY 4.0; commercial use with attribution",
        "voice":"Parisa speaker ID 0","generation":tiny,"wall_seconds_including_session_setup":round(tiny_wall,3),
        "wav":tiny_wav,"pronunciation_frontend":{"diagnostic":"Persian G2P phoneme chunks","chunks":tiny.get("phonemes",[])},
        "required_attribution":"Powered by tiny-ava (Mehdi Allahyari / OncillaAI)"}
    from ava_tts import Ava
    ava_path=out/"parisa-ava-82m.wav"
    t0=time.perf_counter(); ava=Ava.from_pretrained(str(Path(a.ava_model_dir)))
    load=time.perf_counter()-t0
    t1=time.perf_counter(); ava.save(TEXT,str(ava_path),speed=1.0)
    synth=time.perf_counter()-t1
    result["models"]["ava_82m"]={"status":"generated","license":"Apache-2.0",
        "voice":"single built-in Persian voice; not a user-approved Parisa identity",
        "wav":wav_metrics(ava_path,synth,load),
        "pronunciation_frontend":{"diagnostic":"Bundled Persian normalization, Homo-GE2PE G2P and pronunciation overrides",
        "note":"Public Ava API does not expose the final phoneme sequence."}}
    if a.cilla_wav and Path(a.cilla_wav).is_file():
        cpath=Path(a.cilla_wav)
        result["models"]["cilla_lite"]={"status":"generated","license":"Commercial Pro/Max licence attested for this manual run",
            "voice":"female prompt voice1.wav","wav":wav_metrics(cpath,0.0),
            "pronunciation_frontend":{"diagnostic":"Persian normalization and sentence-wise synthesis frontend"}}
    else:
        result["models"]["cilla_lite"]={"status":"blocked_by_license",
            "reason":"Cilla Lite v1 defaults to CC BY-NC 4.0. Commercial use is prohibited without a purchased Pro/Max licence; no licence was assumed, so weights were not downloaded or executed."}
    (out/"comparison-report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    rows=["| Model | Status | Duration | Synthesis | RTF | WAV |","|---|---|---:|---:|---:|---|"]
    for name,m in result["models"].items():
        w=m.get("wav",{})
        rows.append(f"| {name} | {m['status']} | {w.get('duration_seconds','—')} s | {w.get('synthesis_seconds','—')} s | {w.get('real_time_factor','—')}× | {w.get('file','—')} |")
    report=["# Parisa Persian TTS comparison","",f"**Identical test text:** {TEXT}","",*rows,"",
      "## Pronunciation review","",
      "- tiny-ava: Persian G2P phoneme chunks are included in JSON.",
      "- Ava: bundled Persian G2P frontend is identified; its public API does not expose the final phoneme sequence.",
      "- No automatic ASR/WER or MOS score is claimed. WAV integrity and speed are not pronunciation-quality scores.",
      "- Listen for exact words, ezafe, colloquial articulation, pauses, stress, pitch variation and warmth.",
      "- Cilla Lite is excluded unless a valid commercial Pro/Max licence and gated HF access are explicitly confirmed.",
      "",
      "No model is approved as Parisa's permanent voice by this CI report."]
    (out/"comparison-report.md").write_text("\\n".join(report)+"\\n",encoding="utf-8")
    print(json.dumps({"success":True,"models":result["models"]},ensure_ascii=False))
if __name__=="__main__":
    main()
