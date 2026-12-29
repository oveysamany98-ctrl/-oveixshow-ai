import unittest
from parisa_tts import (SYMBOLS,SYMBOL_TO_ID,byt5_encode,byt5_decode,ensure_mark,
 normalize_text,repr1_to_words,split_punctuation_chunks,split_sentences,validate_persian_text,_load_manifest,sentence_gap_seconds)

class ParisaTtsTests(unittest.TestCase):
 def test_whitespace(self): self.assertEqual(validate_persian_text("  سلام\n پریسا  "),"سلام پریسا")
 def test_empty(self):
  with self.assertRaises(ValueError): validate_persian_text(" ")
 def test_non_persian(self):
  with self.assertRaises(ValueError): validate_persian_text("Hello there")
 def test_latin_not_silently_mispronounced(self):
  with self.assertRaises(ValueError): validate_persian_text("سلام ChatGPT")
 def test_limit(self):
  with self.assertRaises(ValueError): validate_persian_text("ا"*12001)
 def test_char_map(self): self.assertEqual(normalize_text("ك ي ة، تست؟"),"ک ی ه, تست?")

 def test_explicit_brand_override_preserves_short_vowels_and_spaces_after_punctuation(self):
  import os
  from unittest.mock import patch
  source="سَلام،بَچّه‌ها تا آخَرِ این ویدیو، در کِنارَم بِمونید"
  with patch.dict(os.environ,{"PARISA_TTS_NORMALIZATION":"brand_v_override"}):
   actual=normalize_text(source)
  self.assertIn("َ",actual)
  self.assertIn("ِ",actual)
  self.assertIn("سَلام, بَچّه‌ها",actual)
  self.assertIn("ویدیو, در",actual)

 def test_unapproved_default_stays_on_baseline_normalization(self):
  import os
  from unittest.mock import patch
  with patch.dict(os.environ,{},clear=True):
   actual=normalize_text("اویکس‌شو")
  self.assertEqual(actual,"اویکس‌شو")

 def test_gated_worker_uses_owner_approved_parisa_profile(self):
  from pathlib import Path
  workflow=(Path(__file__).resolve().parents[1]/".github"/"workflows"/"media-worker.yml").read_text(encoding="utf-8")
  self.assertIn("PARISA_TTS_NORMALIZATION: brand_v_override",workflow)
  self.assertIn('PARISA_TTS_SPEED: "0.96"',workflow)
  self.assertIn('PARISA_TTS_PITCH_SHIFT: "0.02"',workflow)
  self.assertIn('PARISA_TTS_PITCH_RANGE: "1.12"',workflow)
  self.assertIn("vars.MEDIA_WORKER_ENABLED == 'true'",workflow)
  self.assertIn("steps.secrets-check.outputs.ready == 'true'",workflow)

 def test_human_diacritics_mode_is_supported_and_preserves_marks(self):
  import os
  from unittest.mock import patch
  with patch.dict(os.environ,{"PARISA_TTS_NORMALIZATION":"human_diacritics"}):
   actual=normalize_text("سَلام،بَچّه‌ها!")
  self.assertEqual(actual,"سَلام, بَچّه‌ها!")

 def test_byt5_roundtrip(self):
  s="سلام پریسا"; ids=byt5_encode(s); self.assertEqual(ids[-1],1); self.assertEqual(byt5_decode(ids[:-1]),s)
 def test_symbol_table(self):
  self.assertEqual(len(SYMBOLS),84); self.assertEqual(SYMBOL_TO_ID["<bos>"],1); self.assertEqual(SYMBOL_TO_ID["ʒ"],30)
 def test_zh_digraph(self):
  words=repr1_to_words("zhA"); self.assertEqual(words[0][0],("ʒ",0)); self.assertEqual(words[0][1],("ɑ",1))
 def test_stress(self):
  words=repr1_to_words("salam"); self.assertTrue(any(level==1 for _,level in words[0]))
 def test_mark(self):
  self.assertEqual(ensure_mark("سلام"),"سلام."); self.assertEqual(ensure_mark("سلام؟"),"سلام؟")
 def test_sentence_gap_default_and_configured_value(self):
  import os
  from unittest.mock import patch
  with patch.dict(os.environ,{},clear=True):
   self.assertEqual(sentence_gap_seconds(),0.10)
  with patch.dict(os.environ,{"PARISA_TTS_SENTENCE_GAP_SECONDS":"0.28"}):
   self.assertEqual(sentence_gap_seconds(),0.28)

 def test_sentence_gap_rejects_invalid_values(self):
  import os
  from unittest.mock import patch
  for value in ("abc","-0.1","1.6"):
   with patch.dict(os.environ,{"PARISA_TTS_SENTENCE_GAP_SECONDS":value}):
    with self.assertRaises(ValueError): sentence_gap_seconds()

 def test_sentences(self): self.assertEqual(split_sentences("سلام. خوبی؟"),["سلام.","خوبی؟"])
 def test_long_clauses(self): self.assertEqual(len(split_sentences("الف"*50+"، "+"ب"*50)),2)
 def test_punctuation(self):
  self.assertEqual(split_punctuation_chunks(normalize_text("سلام، دنیا!")),[(False,"سلام"),(True,","),(False,"دنیا"),(True,"!")])

 def test_committed_manifest_matches_frontend(self):
  from pathlib import Path
  manifest=_load_manifest(Path("."))
  self.assertEqual(manifest["sample_rate"],24000)
  self.assertEqual(manifest["voices"][0],"parisa")
  self.assertEqual(len(manifest["symbols"]),84)
 def test_g2p_greedy_decoder_tensor_contract(self):
  try:
   import numpy as np
  except ImportError:
   self.skipTest("numpy is an optional dependency and is installed only in the dedicated TTS validation job")
  from parisa_tts import run_fa_g2p
  class Encoder:
   def run(self,names,inputs):
    self.inputs=inputs
    return [np.zeros((1,inputs["input_ids"].shape[1],4),dtype=np.float32)]
  class Decoder:
   def __init__(self): self.calls=0
   def run(self,names,inputs):
    self.calls+=1
    logits=np.full((1,inputs["decoder_input_ids"].shape[1],259),-10,dtype=np.float32)
    logits[0,-1,100 if self.calls==1 else 1]=10
    return [logits]
  enc=Encoder(); dec=Decoder()
  self.assertEqual(run_fa_g2p("ا",enc,dec),"a")
  self.assertEqual(set(enc.inputs),{"input_ids","attention_mask"})
  self.assertTrue(isinstance(enc.inputs["input_ids"],np.ndarray))
  self.assertEqual(dec.calls,2)


 def test_human_diacritics_mode_keeps_owner_brand_pronunciation(self):
  import os
  from unittest.mock import patch
  with patch.dict(os.environ,{"PARISA_TTS_NORMALIZATION":"human_diacritics"}):
   actual=repr1_to_words("dummy",["اویکس"])
  self.assertEqual(actual,[[("oː",1),("v",0),("eɪ",0),("k",0),("s",0)]])

 def test_contextual_greeting_and_conjunction_g2p_overrides(self):
  import os
  from unittest.mock import patch
  with patch.dict(os.environ,{"PARISA_TTS_NORMALIZATION":"brand_v_override"}):
   actual=repr1_to_words("salam-e bacheha va emruz",["سلام","بچه‌ها","و","امروز"])
  self.assertEqual(actual[0],[( "s",0),("a",0),("l",0),("ɑ",1),("m",0)])
  self.assertEqual(actual[2],[("o",1)])

 def test_owner_approved_pronunciation_lexicon(self):
  import os
  from unittest.mock import patch
  expected={
   "اویکس":[("oː",1),("v",0),("eɪ",0),("k",0),("s",0)],
   "چطوره":[("tʃ",0),("e",0),("t",0),("o",1),("r",0),("e",0)],
   "بررسی":[("b",0),("a",1),("r",0),("r",0),("e",0),("s",0),("i",0)],
   "کنارم":[("k",0),("e",0),("n",0),("ɑː",1),("r",0),("a",0),("m",0)],
   "بمونین":[("b",0),("e",0),("m",0),("uː",1),("n",0),("i",0),("n",0)],
  }
  with patch.dict(os.environ,{"PARISA_TTS_NORMALIZATION":"brand_v_override"}):
   for word,phones in expected.items():
    actual=repr1_to_words("dummy",[word])
    self.assertEqual(actual,[phones],word)

if __name__=="__main__": unittest.main()
