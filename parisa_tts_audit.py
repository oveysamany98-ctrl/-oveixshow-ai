"""Persian pronunciation proxy audit for tiny-ava v2 WAV audition presets.

Uses multilingual Whisper small on CPU. ASR metrics are diagnostic proxies only:
they do not establish human-perceived naturalness, prosody, or voice identity.
"""
from __future__ import annotations
import argparse, json, re, unicodedata
from pathlib import Path

REFERENCE = "سلام بچه‌ها! حالتون چطوره؟ خوش اومدین به اویکس‌شو. من پریسا هستم و امروز قراره با هم یه موضوع جالب و متفاوت رو بررسی کنیم. پس تا آخر ویدیو کنارم بمونین!"

def normalize_fa(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "")
    table = str.maketrans({"ي":"ی","ى":"ی","ك":"ک","ۀ":"ه","ة":"ه","ؤ":"و","إ":"ا","أ":"ا"})
    text = text.translate(table).replace("\u200c", " ")
    text = re.sub(r"[\u064b-\u065f\u0670]", "", text)
    text = re.sub(r"[^\w\u0600-\u06ff ]", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def edit_distance(a, b):
    prev=list(range(len(b)+1))
    for i, ca in enumerate(a, 1):
        cur=[i]
        for j, cb in enumerate(b, 1):
            cur.append(min(cur[-1]+1, prev[j]+1, prev[j-1]+(ca != cb)))
        prev=cur
    return prev[-1]

def metrics(reference, hypothesis):
    r=normalize_fa(reference).split()
    h=normalize_fa(hypothesis).split()
    word_edits=edit_distance(r,h)
    char_edits=edit_distance(list("".join(r)),list("".join(h)))
    return {
      "reference_words":len(r),"hypothesis_words":len(h),
      "word_errors":word_edits,"wer":round(word_edits/max(1,len(r)),4),
      "reference_characters":len("".join(r)),
      "character_errors":char_edits,
      "cer":round(char_edits/max(1,len("".join(r))),4)
    }

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--audio-dir",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--model",default="small")
    p.add_argument("--cache-dir",default=".cache/whisper-small")
    a=p.parse_args()
    from faster_whisper import WhisperModel
    root=Path(a.audio_dir)
    model=WhisperModel(a.model,device="cpu",compute_type="int8",download_root=a.cache_dir,cpu_threads=2,num_workers=1)
    report={
      "model":"tiny-ava-v2","voice_id":0,"asr_model":"faster-whisper multilingual "+a.model,
      "asr_language":"fa","device":"cpu/int8","reference_text":REFERENCE,
      "note":"WER/CER are approximate ASR-based pronunciation/intelligibility proxies, not human evaluation, naturalness, prosody, MOS, or voice-identity scores.",
      "samples":[]
    }
    for path in sorted(root.glob("parisa-*.wav")):
        name=path.stem.removeprefix("parisa-")
        segments, info=model.transcribe(str(path),language="fa",beam_size=5,vad_filter=False,condition_on_previous_text=False)
        transcript=" ".join(s.text.strip() for s in segments).strip()
        report["samples"].append({"preset":name,"file":path.name,"asr_transcript":transcript,**metrics(REFERENCE,transcript)})
    Path(a.output).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    md=["# Parisa Persian pronunciation proxy audit","",
        "ASR model: faster-whisper multilingual small, CPU int8.","",
        "> WER/CER are diagnostic ASR proxies only. They do not measure naturalness, prosody, emotional delivery, MOS, or voice identity. Human listening remains required.","",
        "| Preset | WER | CER | ASR transcript |","|---|---:|---:|---|"]
    for s in report["samples"]:
        md.append(f"| {s['preset']} | {s['wer']:.4f} | {s['cer']:.4f} | {s['asr_transcript'].replace('|','/')} |")
    (Path(a.output).with_suffix(".md")).write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__": main()
