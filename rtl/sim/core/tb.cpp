// tb image.bin tokens.txt(tok sample greedy)  trace(0/1) : flux d'octets ideal a la place de la flash
#include "Vkarl_core.h"
#include "verilated.h"
#include <cstdio>
#include <vector>
int main(int c, char** v) {
  std::vector<unsigned char> img(4 << 20, 0xff); FILE* f = fopen(v[1], "rb"); fread(&img[0x220000], 1, img.size() - 0x220000, f); fclose(f);
  struct T { int t, s, g; }; std::vector<T> toks; T t; f = fopen(v[2], "r"); while (fscanf(f, "%d %d %d", &t.t, &t.s, &t.g) == 3) toks.push_back(t); fclose(f);
  int trace = atoi(v[3]); Vkarl_core d; unsigned long cyc = 0, t0 = 0; unsigned addr = 0; int wait = 0; size_t i = 0; bool active = false, inflight = false; int prev = 0;
  d.clear = 0; d.tok_valid = 0; d.clk = 0; d.eval();
  while (true) {
    d.s_valid = active && !wait; d.s_data = img[addr & 0x3fffff];
    if (!inflight && d.tok_ready && i < toks.size()) { d.tok = toks[i].t < 0 ? prev : toks[i].t; d.tok_sample = toks[i].s; d.greedy = toks[i].g; d.tok_valid = 1; } else d.tok_valid = 0;
    d.eval();
    bool take = d.s_valid && d.s_ready, go = d.tok_valid && d.tok_ready, st = d.fl_start, sp = d.fl_stop; unsigned na = d.fl_addr;
    d.clk = 1; d.eval(); d.clk = 0; d.eval(); cyc++;
    if (take) addr++; if (wait) wait--; if (st) { addr = na; active = true; wait = 2; } else if (sp) active = false;
    if (go) { inflight = true; t0 = cyc; i++; if (trace) printf("T %zu\n", i - 1); }
    if (trace && d.dbg_we) printf("%d %d %d\n", d.dbg_sel, d.dbg_addr, (int)d.dbg_data);
    if (d.out_valid) { prev = d.out_tok; printf("O %d\n", prev); }
    if (inflight && !go && d.tok_ready) { inflight = false; if (trace || i == toks.size()) fprintf(stderr, "token %zu : %lu clk\n", i - 1, cyc - t0); if (i == toks.size()) return 0; }
    if (cyc - t0 > 20000000) { fprintf(stderr, "BLOQUE\n"); return 1; }
  }
}
