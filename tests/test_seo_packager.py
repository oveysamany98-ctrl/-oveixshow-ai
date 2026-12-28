import json, unittest
from seo_packager import SEOValidationError, parse_seo_package, validate_seo_package
def sample():
 return {"title_options":["عنوان اول جذاب","عنوان دوم متفاوت","عنوان سوم دقیق"],"recommended_title":"عنوان اول جذاب","description":"توضیح دقیق و فارسی درباره محتوای واقعی این ویدیو.","hashtags":["#اویکس_شو","#ویدیو","#سرگرمی"],"keywords":["اویکس شو","سرگرمی","ویدیوی فارسی","طنز","داستان"],"thumbnail_concept":"یک سوژه مرکزی متناسب با محتوای ویدیو","thumbnail_prompt":"Create a clear original YouTube thumbnail matching the supplied script content, with a strong focal point and clean composition."}
class Tests(unittest.TestCase):
 def test_long_video_only(self):
  out=validate_seo_package({"long_video":sample(),"short":None}); self.assertEqual(out["long_video"]["thumbnail_aspect_ratio"],"16:9"); self.assertIsNone(out["short"])
 def test_short_requires_explicit_excerpt(self):
  both={"long_video":sample(),"short":sample()}; self.assertEqual(validate_seo_package(both,require_short=True)["short"]["thumbnail_aspect_ratio"],"9:16")
  with self.assertRaises(SEOValidationError): validate_seo_package({"long_video":sample(),"short":None},require_short=True)
  with self.assertRaises(SEOValidationError): validate_seo_package(both)
 def test_recommended_title_must_match(self):
  value={"long_video":sample(),"short":None}; value["long_video"]["recommended_title"]="غیر از گزینه‌ها"
  with self.assertRaises(SEOValidationError): validate_seo_package(value)
 def test_reject_duplicates_and_bad_hashtag(self):
  value={"long_video":sample(),"short":None}; value["long_video"]["title_options"][1]=value["long_video"]["title_options"][0]
  with self.assertRaises(SEOValidationError): validate_seo_package(value)
  value={"long_video":sample(),"short":None}; value["long_video"]["hashtags"][0]="#هشتگ دارای فاصله"
  with self.assertRaises(SEOValidationError): validate_seo_package(value)
 def test_reject_bad_counts_and_prompt_size(self):
  value={"long_video":sample(),"short":None}; value["long_video"]["keywords"]=["یک","دو"]
  with self.assertRaises(SEOValidationError): validate_seo_package(value)
  value={"long_video":sample(),"short":None}; value["long_video"]["thumbnail_prompt"]="x"*4001
  with self.assertRaises(SEOValidationError): validate_seo_package(value)
 def test_json_fence(self):
  raw="```json\n"+json.dumps({"long_video":sample(),"short":None},ensure_ascii=False)+"\n```"
  self.assertEqual(parse_seo_package(raw)["long_video"]["recommended_title"],"عنوان اول جذاب")
  with self.assertRaises(SEOValidationError): parse_seo_package("not json")
if __name__=="__main__": unittest.main()