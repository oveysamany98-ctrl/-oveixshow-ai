import unittest
from parisa_tts import (SYMBOLS,SYMBOL_TO_ID,byt5_encode,byt5_decode,ensure_mark,
 normalize_text,repr1_to_words,split_punctuation_chunks,split_sentences,validate_persian_text)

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
 def test_sentences(self): self.assertEqual(split_sentences("سلام. خوبی؟"),["سلام.","خوبی؟"])
 def test_long_clauses(self): self.assertEqual(len(split_sentences("الف"*50+"، "+"ب"*50)),2)
 def test_punctuation(self):
  self.assertEqual(split_punctuation_chunks("سلام، دنیا!"),[(False,"سلام"),(True,","),(False,"دنیا"),(True,"!")])

if __name__=="__main__": unittest.main()
