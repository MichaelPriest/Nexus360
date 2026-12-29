import unittest
from core.store.resume import response_plan

class ResumeTests(unittest.TestCase):
    def test_append(self):
        h = {"Content-Range":"bytes 3-9/10","Content-Length":"7","ETag":'"v1"'}
        self.assertEqual(response_plan(206,h,3,10,'"v1"'),"append")
        for validator in (None,'"v2"','W/"v1"'):
            with self.assertRaises(ValueError):
                response_plan(206,h,3,10,validator)
        h["Content-Range"]="bytes 2-9/10"
        with self.assertRaises(ValueError):
            response_plan(206,h,3,10,'"v1"')
    def test_restart(self):
        self.assertEqual(response_plan(200,{"Content-Length":"10"},3,10),"restart")
        self.assertEqual(response_plan(200,{"Content-Length":"10"},0,10),"write")
    def test_encoding(self):
        with self.assertRaises(ValueError):
            response_plan(200,{"Content-Length":"10","Content-Encoding":"gzip"},0,10)
