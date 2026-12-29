"""Aggregate nine Parisa TTS repeatability auditions (3 presets x 3 repeats)."""
from __future__ import annotations
import argparse, json, math
from collections import defaultdict
from pathlib import Path

LABELS = {
 "warm-baseline":"warm baseline",
 "warm-faster":"warm faster",
 "warm-higher-pitch":"warm higher pitch",
}


def render_markdown(lines: list[str]) -> str:
    """Render report lines with real newline separators for a valid Markdown file."""
    return "\n".join(lines) + "\n"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--audio-dir",required=True)
    p.add_argument("--audit-json",required=True)
    p.add_argument("--output",required=True)
    a=p.parse_args()
    # Keep the Markdown renderer importable in lightweight app/test environments.
    import numpy as np
    import soundfile as sf
    root=Path(a.audio_dir)
    audit=json.loads(Path(a.audit_json).read_text(encoding="utf-8"))
    grouped=defaultdict(list)
    for s in audit["samples"]:
        stem=Path(s["file"]).stem.removeprefix("parisa-")
        base, repeat=stem.rsplit("-r",1)
        grouped[base].append((int(repeat),s))
    result={"note":"ASR WER/CER are proxies only; repeated WAV stability is measured using duration, level and waveform correlation. None of these metrics proves human naturalness.","presets":[]}
    md=["# Parisa TTS repeatability report","",
        "Three presets, three repeated generations each. WAV stability uses duration, RMS, peak and pairwise waveform correlation after alignment.",
        "ASR WER/CER are approximate recognition proxies, not human pronunciation or naturalness scores.","",
        "| Preset | Mean WER | WER range | Mean CER | CER range | Duration spread | RMS spread | Min pair correlation |",
        "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for base in ["warm-baseline","warm-faster","warm-higher-pitch"]:
        items=sorted(grouped.get(base,[]))
        if len(items)!=3: raise SystemExit(f"Expected 3 ASR results for {base}; got {len(items)}")
        audio_metrics=[]
        waves=[]
        for repeat,s in items:
            path=root/s["file"]
            x,sr=sf.read(path,dtype="float64")
            if sr!=24000 or x.ndim!=1 or not np.isfinite(x).all(): raise SystemExit(f"Invalid WAV {path}")
            waves.append(x)
            audio_metrics.append({"repeat":repeat,"file":path.name,"duration_s":len(x)/sr,"rms":float(np.sqrt(np.mean(x*x))),"peak":float(np.max(np.abs(x))),"wer":s["wer"],"cer":s["cer"],"transcript":s["asr_transcript"]})
        correlations=[]
        for i in range(len(waves)):
            for j in range(i+1,len(waves)):
                n=min(len(waves[i]),len(waves[j]))
                x=waves[i][:n]; y=waves[j][:n]
                if np.std(x)<1e-10 or np.std(y)<1e-10: corr=0.0
                else: corr=float(np.corrcoef(x,y)[0,1])
                correlations.append(corr)
        wer=[x["wer"] for x in audio_metrics]; cer=[x["cer"] for x in audio_metrics]
        durations=[x["duration_s"] for x in audio_metrics]; rms=[x["rms"] for x in audio_metrics]
        item={"preset":base,"label":LABELS[base],"repeats":audio_metrics,
          "wer_mean":float(np.mean(wer)),"wer_min":min(wer),"wer_max":max(wer),
          "cer_mean":float(np.mean(cer)),"cer_min":min(cer),"cer_max":max(cer),
          "duration_spread_s":max(durations)-min(durations),"rms_spread":max(rms)-min(rms),
          "pairwise_waveform_correlations":correlations,"min_pairwise_correlation":min(correlations)}
        result["presets"].append(item)
        md.append(f"| {LABELS[base]} | {np.mean(wer):.2%} | {min(wer):.2%}–{max(wer):.2%} | {np.mean(cer):.2%} | {min(cer):.2%}–{max(cer):.2%} | {max(durations)-min(durations):.4f}s | {max(rms)-min(rms):.6f} | {min(correlations):.6f} |")
    md += ["","## Individual repeats",""]
    for item in result["presets"]:
        md.append(f"### {item['label']}")
        md.append("| Repeat | WER | CER | Duration | RMS | Peak | ASR transcript |")
        md.append("|---:|---:|---:|---:|---:|---:|---|")
        for x in item["repeats"]:
            md.append(f"| {x['repeat']} | {x['wer']:.2%} | {x['cer']:.2%} | {x['duration_s']:.3f}s | {x['rms']:.5f} | {x['peak']:.5f} | {x['transcript'].replace('|','/')} |")
        md.append("")
    md += ["## Interpretation guardrails","",
      "- Lower WER/CER is better only as a rough ASR proxy; Persian ASR can mishear colloquial words and channel names.",
      "- Near-identical pairwise waveform correlations indicate deterministic repeat generation, not necessarily a more natural voice.",
      "- Duration and RMS spread indicate technical consistency, not emotional or prosodic quality.",
      "- Human listening is still required before locking Parisa's permanent voice profile."]
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    Path(a.output).with_suffix(".md").write_text(render_markdown(md),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__": main()
