import unittest
from cloud_library import filter_videos,normalize_video,list_query

class CloudTests(unittest.TestCase):
    def test_video_only(self):
        rows=[{"id":"abc","name":"call.mp4","mimeType":"video/mp4","modifiedTime":"2026-12-01T10:00:00Z"},
              {"id":"xyz","name":"notes.txt","mimeType":"text/plain"},
              {"id":"def","name":"other.mp4","mimeType":"video/mp4","modifiedTime":"2026-12-02T10:00:00Z"}]
        self.assertEqual([x.file_id for x in filter_videos(rows)],["def","abc"])
        self.assertEqual([x.file_id for x in filter_videos(rows,"CALL")],["abc"])
        self.assertEqual([x.file_id for x in filter_videos(rows,newest=False)],["abc","def"])
    def test_link(self):
        item=normalize_video({"id":"abc","name":"call.mp4"})
        self.assertEqual(item.web_view_link,"https://drive.google.com/file/d/abc/view")
        self.assertIsNone(normalize_video({"id":"../unsafe","name":"call.mp4"}))
    def test_pagination(self):
        self.assertEqual(list_query("next")["pageToken"],"next")
        self.assertIn("nextPageToken",list_query()["fields"])
        with self.assertRaises(ValueError):list_query(page_size=0)
if __name__=="__main__":unittest.main()
