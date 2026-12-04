# Alpha compact dispatch candidate
Parent #809 exact 91da0bb50333eaa9d1a696fa2e04fbcf153032c9. Separate
from research #810–#813. The SDK dispatcher already checks typed inputs,
byte cap, unique JSON keys and exact canonical encoding. Reuse the
parsed object internally rather than repeating the public compact
decoder. The standalone public checker still enforces its existing
admission before parsing. Internal semantic checks, identity, quotas,
checkpoints, independent replay and public signature unchanged.
Specialized evidence unchanged. No new format or dependency.
Local Python 3.13.5 pilot 498 parity comparisons, six cells, five
pairs/cell. Medians (reference/candidate ms): 8/0/1 0.033530/0.026110;
8/100/1 0.271610/0.257127; 64/1000/10 interval256 2.936017/2.868345;
256/1000/64 interval256 20.050230/19.927925; 1024/4096/64 interval0
39.072904/35.213555; interval256 230.637265/222.517963.
No timing threshold on shared CI; small improvements require replication.
Installed Python 3.12 parity with exact parent and full existing gates.
No release or automatic merge.
