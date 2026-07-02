# countcontrol: can a model output exactly the number of items you ask for?

Ask 'List exactly K <category>' and count the items returned. Exact-count accuracy
by K, the frontier (largest K hit at >=0.5), the signed count error (under/over),
the duplicate rate, and whether numbering the items (externalizing the running
count) helps. plain vs numbered, two model sizes.

## 1.5B

  cond      K=3   K=5   K=8   K=12  K=16  K=20   frontier
  plain     1.00  1.00  1.00  0.65  0.57  0.12    16
  numbered  1.00  1.00  1.00  1.00  1.00  1.00    20

  plain mean signed count error (negative = undercount):
    K3:+0.0  K5:+0.0  K8:+0.0  K12:+0.3  K16:+7.7  K20:+28.6
  plain duplicate rate:
    K3:0.00  K5:0.00  K8:0.00  K12:0.04  K16:0.01  K20:0.19
- numbering shifts the count-frontier by 4 (16 -> 20)
- numbered vs plain (paired): rescue 66 vs sabotage 0, McNemar p=2.711e-20

## 0.5B

  cond      K=3   K=5   K=8   K=12  K=16  K=20   frontier
  plain     1.00  1.00  0.72  0.80  0.05  0.07    12
  numbered  1.00  1.00  1.00  0.90  0.97  1.00    20

  plain mean signed count error (negative = undercount):
    K3:+0.0  K5:+0.0  K8:-0.3  K12:-0.1  K16:+28.4  K20:+45.7
  plain duplicate rate:
    K3:0.00  K5:0.04  K8:0.10  K12:0.27  K16:0.16  K20:0.44
- numbering shifts the count-frontier by 8 (12 -> 20)
- numbered vs plain (paired): rescue 94 vs sabotage 5, McNemar p=2.381e-22

