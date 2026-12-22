import unittest
from fastapi.testclient import TestClient
from backend.main import app,profile,InvalidData,MAX_BYTES

class ProfileTests(unittest.TestCase):
    def test_numeric_blank_and_mixed(self):
        data=profile("a,b,c\n1,yes,\n3,7,4\n,hello,8")
        a,b,c=data["columns"]
        self.assertEqual((a["mean"],a["median"],a["missing"]),(2,2,1))
        self.assertEqual(b["kind"],"text")
        self.assertEqual(c["mean"],6)
    def test_nonfinite_and_extreme(self):
        self.assertEqual(profile("a\nNaN\n3")["columns"][0]["kind"],"text")
        self.assertEqual(profile("a\n1e999")["columns"][0]["kind"],"text")
    def test_quoted_and_bom(self):
        result=profile('\ufeff"region,name",x\n"North, West",4')
        self.assertEqual(result["columns"][0]["name"],"region,name")
    def test_invalid_csv(self):
        for bad in ["", "a,a\n1,2", "a,b\n1", "a\n", "a\n\"unclosed", "a\n"+"x"*501, "a\n"+"1\n"*1001]:
            with self.subTest(bad=bad[:20]),self.assertRaises(InvalidData): profile(bad)
    def test_actual_api_and_isolation(self):
        with TestClient(app) as c:
            self.assertEqual(c.get("/health").status_code,200)
            self.assertEqual(c.get("/").status_code,200)
            self.assertEqual(c.post("/api/profile",json={"csv_text":"x\n1\n3"}).json()["columns"][0]["mean"],2)
            self.assertEqual(c.post("/api/profile",json={"csv_text":"x\n8"}).json()["columns"][0]["mean"],8)
            for path in ["/chat","/analyze","/upload","/charts","/uploads"]:
                self.assertIn(c.post(path,json={}).status_code,(404,405))
            for data in [{"dataset_path":"/nonexistent"},{"csv_text":"x\n1","code":"ignored"},{"csv_text":None}]:
                self.assertEqual(c.post("/api/profile",json=data).status_code,422)
            self.assertEqual(c.post("/api/profile",content=b"x"*(MAX_BYTES+1)).status_code,413)
if __name__=="__main__": unittest.main()
