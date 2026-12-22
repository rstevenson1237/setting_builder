# Three levels

Eleven blocks on three levels, one of each pattern: 124 rooms joined by eighteen ways between blocks. Two ways lead in,
every block has two ways out, and each level is reached by three stairs or more.

```kdl
Design N.a pattern=gate locations="N.1, N.2, N.3, N.4, N.5, N.6, N.7" xyz="-90,-195,0"
Design N.b pattern=quarters turn=90 locations="N.8, N.9, N.10, N.11, N.12, N.13, N.14, N.15, N.16, N.17, N.18, N.19, N.20, N.21, N.22, N.23, N.24" xyz="0,0,0"
Design N.c pattern=streets locations="N.25, N.26, N.27, N.28, N.29, N.30, N.31, N.32, N.33, N.34, N.35, N.36, N.37" xyz="-175,-5,0"
Design N.d pattern=back-way locations="N.38, N.39, N.40, N.41, N.42, N.43, N.44, N.45, N.46, N.47, N.48, N.49" xyz="180,0,0"
Route N.a ends="N.1:south, N.a:south" door=none
Route N.a ends="N.a, N.b"
Route N.a ends="N.a, N.c"
Route N.b ends="N.b, N.c"
Route N.b ends="N.b, N.d"
Route N.d ends="N.46:east, N.d:east" door=none

Design N.e pattern=nave locations="N.50, N.51, N.52, N.53, N.54, N.55, N.56, N.57, N.58, N.59, N.60, N.61, N.62, N.63, N.64" xyz="0,0,-40"
Design N.f pattern=cloister locations="N.65, N.66, N.67, N.68, N.69, N.70, N.71, N.72, N.73" xyz="-170,30,-40"
Design N.g pattern=chapels locations="N.74, N.75, N.76, N.77, N.78, N.79, N.80, N.81, N.82" xyz="180,-20,-40"
Design N.h pattern=rings locations="N.83, N.84, N.85, N.86, N.87, N.88, N.89, N.90, N.91, N.92, N.93, N.94, N.95, N.96, N.97, N.98, N.99" xyz="-100,200,-40"
Route N.e ends="N.e, N.f"
Route N.e ends="N.e, N.g"
Route N.f ends="N.f, N.h"
Route N.e ends="N.e, N.h" door=secret

Design N.i pattern=caves locations="N.100, N.101, N.102, N.103, N.104, N.105, N.106" xyz="0,0,-80"
Design N.j pattern=cleft locations="N.107, N.108, N.109, N.110, N.111, N.112, N.113, N.114" xyz="220,-10,-80"
Design N.k pattern=suites locations="N.115, N.116, N.117, N.118, N.119, N.120, N.121, N.122, N.123, N.124" xyz="110,-170,-80"
Route N.i ends="N.107:west, N.i"
Route N.i ends="N.i, N.k"
Route N.j ends="N.j, N.k" door=locked

Route N.b ends="N.b, N.e"
Route N.c ends="N.c, N.f"
Route N.d ends="N.d, N.g"
Route N.f ends="N.f, N.i"
Route N.g ends="N.g, N.j"
Route N.h ends="N.h, N.i"
Route N.d ends="N.d, N.j"
```
