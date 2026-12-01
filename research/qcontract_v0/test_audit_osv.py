import unittest
from research.qcontract_v0.audit_osv import audit,components
class OSVTests(unittest.TestCase):
    def test_pagination(self):
        packages=[("PyPI","numpy","1.0"),("crates.io","example","1.0")]
        calls=[]
        def fake(q):
            calls.append(q)
            if len(calls)==1:return {"results":[{"vulns":[{"id":"TEST-1"}],"next_page_token":"a"},{}]}
            self.assertEqual(q,[{"package":{"ecosystem":"PyPI","name":"numpy"},"version":"1.0","page_token":"a"}])
            return {"results":[{"vulns":[{"id":"TEST-2"},{"id":"TEST-1"}]}]}
        result=audit(packages,fake)
        self.assertEqual(result[0]["advisories"],["TEST-1","TEST-2"])
        self.assertEqual(result[1]["advisories"],[])
    def test_incomplete(self):
        p=[("PyPI","numpy","1.0")]
        for reply in ({},{"results":[]},{"results":[{"error":"bad"}]},{"results":[{"vulns":[{}]}]},
                      {"results":[{"next_page_token":"repeat"}]}):
            with self.assertRaises(ValueError):audit(p,lambda q:reply)
    def test_no_private_queries(self):
        i={"schema":"qcontract.component-inventory/v1","python":[{"name":"numpy","version":"1"},
           {"name":"qcontract-p02-native-local","version":"1"},{"name":"qcontract-p02-core-local","version":"1"},{"name":"internal-private","version":"1"}],
           "cargo_resolution":{"root":"root"},"rust":[{"id":"root","source":None,"name":"local","version":"1"},
           {"id":"public","source":"registry+https://github.com/rust-lang/crates.io-index","name":"pyo3","version":"1"},
           {"id":"private","source":"git+https://private.invalid","name":"private","version":"1"}]}
        packages,local,unknown=components(i)
        self.assertEqual(set(packages),{("PyPI","numpy","1"),("crates.io","pyo3","1")})
        self.assertEqual(len(local),3);self.assertEqual(len(unknown),2)
if __name__=="__main__":unittest.main()
