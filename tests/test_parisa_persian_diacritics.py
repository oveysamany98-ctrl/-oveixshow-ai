import unittest
from parisa_persian_diacritics import auto_diacritize_persian

class PersianDiacriticsTests(unittest.TestCase):
 def test_common_words(self):
  result=auto_diacritize_persian("سلام بچه‌ها، من پریسا هستم. امروز قراره یه موضوع جالب رو بررسی کنیم.")
  for word in ("سَلام","بَچّه‌ها","مَن","پَریسا","هَستَم","اِمروز","قَراره","یِه","جالِب","بَرِّسی"): self.assertIn(word,result)
 def test_context_adds_ezafe_and_colloquial_object_marker(self):
  result=auto_diacritize_persian("سلام بچه‌ها، تا آخر این ویدیو رو در کنارم بمونید.")
  self.assertIn("آخَرِ این ویدیو رُو دَر کِنارَم",result)
 def test_manual_marks_win(self):
  source="سَلام، بَچّه‌ها؛ مَن پَریسا هَستَم."
  self.assertEqual(auto_diacritize_persian(source),source)
 def test_unknown_and_punctuation(self):
  self.assertEqual(auto_diacritize_persian("سلام، واژه‌نامه‌ناشناخته؟"),"سَلام، واژه‌نامه‌ناشناخته؟")
 def test_idempotent(self):
  source="سلام بچه‌ها، تا آخر ویدیو کنارم بمونین."
  once=auto_diacritize_persian(source)
  self.assertEqual(auto_diacritize_persian(once),once)
if __name__=="__main__": unittest.main()
