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
 def test_every_lexicon_entry_is_applied(self):
  from parisa_persian_diacritics import LEXICON
  for source, expected in LEXICON.items():
   # Entries that already contain combining marks are intentionally preserved verbatim.
   if any(__import__("unicodedata").category(ch) == "Mn" for ch in source):
    continue
   with self.subTest(source=source):
    self.assertEqual(auto_diacritize_persian(source), expected)

 def test_pre_marked_lexicon_entries_are_preserved_verbatim(self):
  from parisa_persian_diacritics import LEXICON
  for source in LEXICON:
   if any(__import__("unicodedata").category(ch) == "Mn" for ch in source):
    with self.subTest(source=source):
     self.assertEqual(auto_diacritize_persian(source), source)

 def test_lexicon_does_not_change_adjacent_punctuation_or_words(self):
  self.assertEqual(
   auto_diacritize_persian("سلام، پریسا! واژه‌ناشناخته؟"),
   "سَلام، پَریسا! واژه‌ناشناخته؟"
  )

if __name__=="__main__": unittest.main()
