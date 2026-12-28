"""tiny-ava v2 Persian Parisa TTS, using ONNX Runtime CPU.

Persian G2P frontend is ported from mallahyari/tiny-ava/demo/worker.js.
Weights are operator-provisioned; this module never downloads model files.
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, sys, time, unicodedata
from pathlib import Path
from typing import Any

SAMPLE_RATE=24000
VOICE_ID=0
MODEL_SHA256="ee49d4f51882cd7acbcd28ce7ace570e47897018d03db410b6b883bcc818bed2"
MAX_TEXT_CHARS=12000
SYMBOLS=["<pad>","<bos>","<eos>","<sp>","<unk>",",",".","?","!",";",":",'"',"'", "(",")","—","…",
"p","b","t","d","k","ɡ","f","v","θ","ð","s","z","ʃ","ʒ","h","m","n","ŋ","l","ɹ","j","w","tʃ","dʒ","ɾ","ʔ","q","x","r",
"ə","ɐ","ɚ","ᵻ","ɪ","i","iː","ɛ","æ","ʌ","ɑː","ɔ","ɔː","ʊ","uː","ɜː","eɪ","aɪ","ɔɪ","oʊ","aʊ","iə","oː","ɑːɹ","ɔːɹ","oːɹ","ɪɹ","ɛɹ","ʊɹ","aɪɚ","aɪə","əl","n̩","a","e","o","u","ɑ"]
SYMBOL_TO_ID={s:i for i,s in enumerate(SYMBOLS)}
PHONE_SET=set(SYMBOLS[17:])
VOWELS=set(SYMBOLS[46:])
PUNCT=set([",",".","?","!",";",":",'"',"'", "(",")","—","…"])
REPR1={"a":"a","A":"ɑ","e":"e","o":"o","i":"i","u":"u","p":"p","b":"b","t":"t","d":"d","k":"k","g":"ɡ","q":"q","?":"ʔ","f":"f","v":"v","s":"s","z":"z","S":"ʃ","Z":"ʒ",";":"ʒ","x":"x","h":"h","C":"tʃ","j":"dʒ","m":"m","n":"n","l":"l","r":"r","y":"j"}
CHAR_MAP={"\u064a":"\u06cc","\u0649":"\u06cc","\u0643":"\u06a9","\u0629":"\u0647","\u06c0":"\u0647","\u0623":"\u0627","\u0625":"\u0627","\u0671":"\u0627","\u0640":"","\u200b":"","\u200d":"","\ufeff":"","\u00a0":" ","،":",","؟":"?","؛":";","«":'"',"»":'"',"‘":"'","’":"'","“":'"',"”":'"',"–":"—","―":"—"}

def validate_persian_text(text:str)->str:
    value=re.sub(r"\s+"," ",str(text or "")).strip()
    if not value: raise ValueError("Narration text is empty.")
    if len(value)>MAX_TEXT_CHARS: raise ValueError("Narration exceeds 12,000 characters.")
    if not re.search(r"[\u0600-\u06ff]",value): raise ValueError("Narration must contain Persian text.")
    if re.search(r"[A-Za-z]",value): raise ValueError("Latin words are not enabled yet; write brand names phonetically in Persian.")
    return value

def normalize_text(text:str)->str:
    """Normalize Persian text with opt-in pronunciation experiments.

    baseline: existing production-like behavior.
    brand_split: separate the channel brand at the compound boundary.
    vowel_hints: preserve explicit short-vowel marks and add experimental hints
                 for the brand and two commonly misrecognized words.
    phrase_pause: add a punctuation pause before the closing request.
    """
    mode=os.environ.get("PARISA_TTS_NORMALIZATION","brand_v_override").strip().lower()
    if mode not in {"baseline","brand_split","vowel_hints","phrase_pause","brand_v_override","human_diacritics"}:
        raise ValueError(f"Unsupported PARISA_TTS_NORMALIZATION: {mode}")
    s=unicodedata.normalize("NFC",text)
    s="".join(CHAR_MAP.get(c,c) for c in s)
    if mode in {"brand_split","brand_v_override","human_diacritics"}:
        s=re.sub(r"اویکس[\u200c\s-]*شو","اویکس شو",s)
    elif mode=="vowel_hints":
        s=re.sub(r"اویکس[\u200c\s-]*شو","اویِکس شو",s)
        s=s.replace("چطوره","چِطوره")
        s=s.replace("بررسی","بَرِّسی")
    elif mode=="phrase_pause":
        s=re.sub(r"کنارم\s+بمونین","کنارم، بمونین",s)
    # Preserve explicit Arabic/Persian short-vowel marks. The old default
    # stripped them before G2P, discarding owner-authored pronunciation guidance.
    # Only the legacy baseline experiment retains its historical stripping behavior.
    if mode=="baseline":
        s=re.sub(r"[\u064b-\u064d\u0652-\u065f\u0670]","",s)
    s=re.sub(r"([,;:!?])(?=\S)",r"\1 ",s)
    # Preserve explicit short-vowel marks for G2P.
    s=re.sub(r"\.{3,}","…",s)
    s=re.sub(r"-{2,}|\s-\s","—",s)
    s=re.sub(r"\u200c+","\u200c",s)
    s=re.sub(r"\s+\u200c|\u200c\s+"," ",s)
    return re.sub(r"\s+"," ",s).strip()

def split_sentences(text:str)->list[str]:
    cleaned=re.sub(r"[\s\ufeff]+"," ",text).strip()
    if not cleaned:return []
    raw=re.split(r'(?<=[.!؟?…])\s+|(?<=[.!؟?…]["\')\]»])\s+',cleaned)
    out=[]
    for s in (x.strip() for x in raw):
        if not s or not re.search(r"[\w\u0600-\u06ff]",s):continue
        if len(s)<=95:out.append(s);continue
        clauses=[x.strip() for x in re.split(r"(?<=[،,؛;:—])\s+",s) if x.strip() and re.search(r"[\w\u0600-\u06ff]",x)]
        out.extend(clauses if len(clauses)>1 else [s])
    return out

def ensure_mark(text:str)->str:
    s=text.strip()
    return s if not s or s[-1] in ".!؟?…،,;؛:" else s+"."

def split_punctuation_chunks(text:str)->list[tuple[bool,str]]:
    pieces=[]; start=0
    for i,ch in enumerate(text):
        if ch not in PUNCT:continue
        prev=text[i-1] if i else ""; nxt=text[i+1] if i+1<len(text) else ""
        if ch=="'" and prev.isascii() and prev.isalnum() and nxt.isascii() and nxt.isalnum():continue
        if ch in ".,:" and prev.isdigit() and nxt.isdigit():continue
        seg=text[start:i].strip()
        if seg:pieces.append((False,seg))
        pieces.append((True,ch));start=i+1
    tail=text[start:].strip()
    if tail:pieces.append((False,tail))
    return pieces

def byt5_encode(text:str)->list[int]:
    return [b+3 for b in text.encode("utf-8")]+[1]

def byt5_decode(ids)->str:
    return bytes(int(x)-3 for x in ids if 3<=int(x)<=258).decode("utf-8",errors="replace").strip()

def run_fa_g2p(clause:str,enc_session:Any,dec_session:Any,max_len:int=256)->str:
    import numpy as np
    ids=np.asarray(byt5_encode(clause),dtype=np.int64).reshape(1,-1)
    mask=np.ones(ids.shape,dtype=np.int64)
    hidden=enc_session.run(["encoder_hidden_states"],{
      "input_ids":ids,
      "attention_mask":mask})[0]
    decoded=[0]
    for _ in range(max_len):
        d=np.asarray(decoded,dtype=np.int64).reshape(1,-1)
        logits=dec_session.run(["logits"],{
          "decoder_input_ids":d,
          "encoder_hidden_states":hidden,
          "encoder_attention_mask":mask})[0]
        token=int(np.argmax(logits[0,len(decoded)-1,:]))
        if token==1:break
        decoded.append(token)
    else:raise RuntimeError("G2P decoder exceeded 256 tokens.")
    return byt5_decode(decoded[1:])

def repr1_to_words(repr1:str,source_words:list[str]|None=None):
    words=[]
    for word_index,raw in enumerate(repr1.strip().split()):
        # Exact owner-approved pronunciation for the channel brand.
        # "اویکس" is spoken /oːveɪks/: long o + V + "ay" + k + s.
        if os.environ.get("PARISA_TTS_NORMALIZATION","brand_v_override").strip().lower() in {"brand_v_override","human_diacritics"} and source_words and word_index<len(source_words):
            source=re.sub(r"[\u064b-\u065f\u0670]","",source_words[word_index]).strip("،,.;:!?؟")
            next_source = ""
            if word_index + 1 < len(source_words):
                next_source = re.sub(r"[\u064b-\u065f\u0670]", "", source_words[word_index + 1]).strip("،,.;:!?؟")
            # In this greeting, سلام is a direct address, not an ezafe construct.
            # The G2P model emitted salam-e; suppress that spurious final /e/.
            if source == "سلام" and next_source == "بچه‌ها":
                words.append([("s", 0), ("a", 0), ("l", 0), ("ɑ", 1), ("m", 0)])
                continue
            # The colloquial Persian conjunction و is /o/ in connected narration,
            # not the model's literal /va/ reading of the isolated letter.
            if source == "و":
                words.append([("o", 1)])
                continue
            # Owner-approved lexical pronunciations; keep the brand's /v/ fixed.
            lexicon={
                "اویکس":[("oː",1),("v",0),("eɪ",0),("k",0),("s",0)],
                "چطوره":[("tʃ",0),("e",0),("t",0),("o",1),("r",0),("e",0)],
                "بررسی":[("b",0),("a",1),("r",0),("r",0),("e",0),("s",0),("i",0)],
                "کنارم":[("k",0),("e",0),("n",0),("ɑː",1),("r",0),("a",0),("m",0)],
                "بمونین":[("b",0),("e",0),("m",0),("uː",1),("n",0),("i",0),("n",0)],
            }
            if source in lexicon:
                words.append(lexicon[source])
                continue
        m=re.match(r"^(.*?)-(ye|e)$",raw)
        stem=m.group(1).replace("-","") if m and m.group(1) else raw.replace("-","")
        ez=m.group(2) if m and m.group(1) else ""
        if len(stem)>=2 and stem[0]=="?" and stem[1] in "aAeoiu":stem=stem[1:]
        phones=[];i=0
        while i<len(stem):
            if stem[i:i+2]=="zh":phones.append(["ʒ",0]);i+=2;continue
            ipa=REPR1.get(stem[i])
            if ipa:phones.append([ipa,0])
            i+=1
        for p in reversed(phones):
            if p[0] in VOWELS:p[1]=1;break
        for c in ez:
            ipa=REPR1.get(c)
            if ipa:phones.append([ipa,2 if ipa in VOWELS else 0])
        if phones:words.append([(str(p),int(stress)) for p,stress in phones])
    return words

def phonemize_sentence(sentence:str,enc_session:Any,dec_session:Any):
    s=normalize_text(ensure_mark(sentence)); symbols=["<bos>"];stress=[0]
    for is_punct,value in split_punctuation_chunks(s):
        if is_punct:
            if symbols[-1]!=value and value in SYMBOL_TO_ID:symbols.append(value);stress.append(0)
            continue
        source_words=value.split()
        repr1=run_fa_g2p(value,enc_session,dec_session)
        for word in repr1_to_words(repr1,source_words):
            if symbols[-1] in PHONE_SET or symbols[-1]=="<unk>":symbols.append("<sp>");stress.append(0)
            for phone,level in word:
                known=phone in PHONE_SET
                symbols.append(phone if known else "<unk>");stress.append(level if known else 0)
    symbols.append("<eos>");stress.append(0)
    if not any(x in PHONE_SET for x in symbols):return None
    return {"symbols":symbols,"ids":[SYMBOL_TO_ID[x] for x in symbols],"stress":stress}

def _sha256(path:Path)->str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def _git_blob_sha1(path:Path)->str:
    h=hashlib.sha1()
    h.update(b"blob "+str(path.stat().st_size).encode("ascii")+b"\0")
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def _asset(root:Path,name:str,env:str|None=None)->Path:
    raw=os.environ.get(env,"").strip() if env else ""
    p=Path(raw).expanduser() if raw else root/name
    if not p.is_file() or p.stat().st_size==0:raise FileNotFoundError(f"Missing tiny-ava asset: {p}")
    return p

def _load_manifest(root:Path)->dict:
    manifest_path=Path(os.environ.get("PARISA_TTS_MANIFEST","")).expanduser() if os.environ.get("PARISA_TTS_MANIFEST","").strip() else root/"tiny-ava-v2.json"
    if not manifest_path.is_file(): manifest_path=Path(__file__).with_name("tiny-ava-v2.json")
    data=json.loads(manifest_path.read_text(encoding="utf-8"))
    if data.get("sample_rate")!=SAMPLE_RATE or data.get("symbols")!=SYMBOLS or "parisa" not in data.get("voices",[]):
        raise RuntimeError("tiny-ava v2 manifest/symbol table mismatch.")
    return data

def _sessions(root:Path,threads:int):
    try:import onnxruntime as ort
    except ImportError as exc:raise RuntimeError("Install requirements-tts.txt on the dedicated worker.") from exc
    if "CPUExecutionProvider" not in ort.get_available_providers():raise RuntimeError("ONNX Runtime CPU provider unavailable.")
    opts=ort.SessionOptions();opts.intra_op_num_threads=threads;opts.inter_op_num_threads=1
    opts.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL;opts.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    model=_asset(root,"tiny-ava-v2.onnx","PARISA_TTS_MODEL")
    expected=os.environ.get("PARISA_TTS_MODEL_SHA256",MODEL_SHA256).lower().strip()
    if expected and _sha256(model)!=expected:raise RuntimeError("tiny-ava v2 model SHA-256 mismatch.")
    enc=_asset(root,"g2p_encoder.onnx","PARISA_TTS_G2P_ENCODER")
    dec=_asset(root,"g2p_decoder.onnx","PARISA_TTS_G2P_DECODER")
    if _git_blob_sha1(enc)!="4552ee4941dd67ff3e4adb26e5c47787cd947b21": raise RuntimeError("Persian G2P encoder Git blob checksum mismatch.")
    if _git_blob_sha1(dec)!="29d7ef2f6c8ca944d9ad655625e1d194a3b757a2": raise RuntimeError("Persian G2P decoder Git blob checksum mismatch.")
    providers=["CPUExecutionProvider"]
    return ort,ort.InferenceSession(str(enc),sess_options=opts,providers=providers),ort.InferenceSession(str(dec),sess_options=opts,providers=providers),ort.InferenceSession(str(model),sess_options=opts,providers=providers)

def sentence_gap_seconds()->float:
    """Return the configured silence between sentence chunks (0–1.5 seconds)."""
    raw=os.environ.get("PARISA_TTS_SENTENCE_GAP_SECONDS","0.10").strip()
    try: gap=float(raw)
    except ValueError as exc: raise ValueError("PARISA_TTS_SENTENCE_GAP_SECONDS must be a number.") from exc
    if not 0.0<=gap<=1.5: raise ValueError("PARISA_TTS_SENTENCE_GAP_SECONDS must be 0–1.5.")
    return gap

def generate_parisa_narration(text:str,output_path:str|Path,model_dir:str|Path|None=None)->dict:
    text=validate_persian_text(text)
    sentence_gap=sentence_gap_seconds()
    configured=model_dir or os.environ.get("PARISA_TTS_MODEL_DIR","")
    if not configured:raise RuntimeError("PARISA_TTS_MODEL_DIR must point to provisioned tiny-ava v2 assets.")
    root=Path(configured).expanduser()
    if not root.is_dir():raise RuntimeError("PARISA_TTS_MODEL_DIR is not a directory.")
    manifest=_load_manifest(root)
    threads=max(1,min(8,int(os.environ.get("PARISA_TTS_THREADS","2"))))
    speed=float(os.environ.get("PARISA_TTS_SPEED","0.96"))
    pitch=float(os.environ.get("PARISA_TTS_PITCH_SHIFT","0.02"))
    pitch_range=float(os.environ.get("PARISA_TTS_PITCH_RANGE","1.12"))
    if not 0.7<=speed<=1.4:raise ValueError("PARISA_TTS_SPEED must be 0.7–1.4.")
    if not -0.232<=pitch<=0.232:raise ValueError("PARISA_TTS_PITCH_SHIFT must be -0.232–0.232.")
    if not 0.7<=pitch_range<=1.4:raise ValueError("PARISA_TTS_PITCH_RANGE must be 0.7–1.4.")
    ort,enc,dec,tts=_sessions(root,threads)
    import numpy as np
    try:import soundfile as sf
    except ImportError as exc:raise RuntimeError("Install soundfile from requirements-tts.txt.") from exc
    waves=[];phones=[];caption_chunks=[];g2p_s=0.;tts_s=0.;started=time.perf_counter()
    for sentence in split_sentences(text):
        t0=time.perf_counter();ph=phonemize_sentence(sentence,enc,dec);g2p_s+=time.perf_counter()-t0
        if not ph:continue
        tokens=np.asarray(ph["ids"],dtype=np.int64).reshape(1,-1)
        stress=np.asarray(ph["stress"],dtype=np.int64).reshape(1,-1)
        if tokens.shape[1]>int(manifest.get("max_tokens",512)):raise ValueError("Phoneme chunk exceeds tiny-ava token limit.")
        inputs={"tokens":tokens,"stress":stress,"voice":np.asarray([VOICE_ID],dtype=np.int64),
          "speed":np.asarray([speed],dtype=np.float32),"pitch_shift":np.asarray([pitch],dtype=np.float32),
          "pitch_range":np.asarray([pitch_range],dtype=np.float32)}
        if {x.name for x in tts.get_inputs()}!=set(inputs):raise RuntimeError("tiny-ava ONNX input contract mismatch.")
        t1=time.perf_counter();wave=tts.run(["audio"],inputs)[0];tts_s+=time.perf_counter()-t1
        wave=np.asarray(wave,dtype=np.float32).reshape(-1)
        if wave.size==0 or not np.isfinite(wave).all() or float(np.max(np.abs(wave)))<1e-5:raise RuntimeError("tiny-ava returned empty/non-finite/silent audio.")
        peak=float(np.max(np.abs(wave)))
        if peak>0.99:wave=wave*(0.99/peak)
        waves.append(wave);phones.append(" ".join(ph["symbols"]))
        caption_chunks.append({"text":sentence,"duration_seconds":round(wave.size/SAMPLE_RATE,6),"gap_after_seconds":sentence_gap})
    if not waves:raise RuntimeError("Nothing pronounceable found in Persian narration.")
    # The WAV has gaps only between chunks, never after the final sentence.
    caption_chunks[-1]["gap_after_seconds"]=0.0
    gap=np.zeros(round(SAMPLE_RATE*sentence_gap),dtype=np.float32)
    parts=[]
    for i,w in enumerate(waves):
        parts.append(w)
        if i<len(waves)-1:parts.append(gap)
    audio=np.concatenate(parts);duration=len(audio)/SAMPLE_RATE
    if not .5<=duration<=3600:raise RuntimeError("Generated narration duration outside accepted range.")
    output=Path(output_path);output.parent.mkdir(parents=True,exist_ok=True)
    sf.write(str(output),audio,SAMPLE_RATE,subtype="PCM_16");info=sf.info(str(output))
    if not output.is_file() or output.stat().st_size<1024 or info.samplerate!=SAMPLE_RATE or info.channels!=1:
        output.unlink(missing_ok=True);raise RuntimeError("Generated WAV failed format/size validation.")
    elapsed=time.perf_counter()-started
    return {"success":True,"file_path":str(output),"file_size":output.stat().st_size,"sample_rate":SAMPLE_RATE,
      "channels":1,"duration_seconds":round(duration,3),"speaker_id":VOICE_ID,"voice":"parisa",
      "engine":"tiny-ava-v2-onnxruntime-cpu","g2p_seconds":round(g2p_s,3),"tts_seconds":round(tts_s,3),
      "total_seconds":round(elapsed,3),"real_time_factor":round(duration/max(elapsed,1e-6),2),
      "phoneme_chunks":len(waves),"sentence_gap_seconds":sentence_gap,"phonemes":phones,"caption_chunks":caption_chunks,"normalization_mode":os.environ.get("PARISA_TTS_NORMALIZATION","brand_v_override"),
      "attribution":"Powered by tiny-ava (Mehdi Allahyari / OncillaAI)","model_license":"CC BY 4.0"}

def main()->int:
    p=argparse.ArgumentParser(description="Generate local Persian Parisa narration with tiny-ava v2")
    p.add_argument("--text",required=True);p.add_argument("--output",required=True);p.add_argument("--model-dir")
    a=p.parse_args()
    try:r=generate_parisa_narration(a.text,a.output,a.model_dir)
    except Exception as e:print(json.dumps({"success":False,"error":str(e)},ensure_ascii=False));return 1
    print(json.dumps(r,ensure_ascii=False));return 0
if __name__=="__main__":sys.exit(main())
