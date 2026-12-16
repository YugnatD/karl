// Normalisation ASCII et encodage glouton "plus long morceau" (identique au futur RTL).
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
typedef int64_t i64;

// UTF-8 -> ASCII imprimable + '\n'. "<|endoftext|>" -> octet 0. Espaces et sauts de ligne multiples fusionnes.
i64 normalize(const uint8_t *s, i64 n, uint8_t *o) {
    static const char eot[] = "<|endoftext|>";
    i64 k = 0;
#define PUT(c) do { uint8_t c_ = (c); \
        if (c_ == ' ' && (k == 0 || o[k-1] == ' ' || o[k-1] == '\n' || o[k-1] == 0)) break; \
        if (c_ == '\n' || c_ == 0) { while (k && (o[k-1] == ' ' || (c_ == 0 && o[k-1] == '\n'))) k--; \
            if (k == 0 || o[k-1] == 0 || (c_ == '\n' && o[k-1] == '\n')) break; } \
        o[k++] = c_; } while (0)
    for (i64 i = 0; i < n;) {
        uint8_t c = s[i];
        if (c == '<' && i + 13 <= n && !memcmp(s + i, eot, 13)) { PUT(0); i += 13; continue; }
        if (c < 0x80) { if (c == '\t') c = ' '; if (c == '\n' || (c >= 32 && c < 127)) PUT(c); i++; continue; }
        if (c == 0xE2 && i + 2 < n && s[i+1] == 0x80) {
            uint8_t d = s[i+2];
            if (d == 0x98 || d == 0x99) PUT('\'');
            else if (d == 0x9C || d == 0x9D) PUT('"');
            else if (d >= 0x90 && d <= 0x95) PUT('-');
            else if (d == 0xA6) { PUT('.'); PUT('.'); PUT('.'); }
            i += 3; continue;
        }
        i++; while (i < n && (s[i] & 0xC0) == 0x80) i++;   // autre caractere : ignore
    }
    return k;
}

// pieces : nv entrees de 8 octets completees par des 0 ; len[i] = 0 => token special, jamais produit.
i64 encode(const uint8_t *s, i64 n, const uint8_t *pieces, const uint8_t *len, int nv, uint16_t *out) {
    int cap = 1, (*ch)[128] = calloc(nv * 8 + 2, sizeof *ch), *id = malloc((nv * 8 + 2) * sizeof(int));
    id[0] = -1;
    for (int v = 0; v < nv; v++) {
        int p = 0;
        for (int j = 0; j < len[v]; j++) {
            int c = pieces[v * 8 + j];
            if (!ch[p][c]) { id[cap] = -1; ch[p][c] = cap++; }
            p = ch[p][c];
        }
        if (len[v]) id[p] = v;
    }
    i64 k = 0;
    for (i64 i = 0; i < n;) {
        if (s[i] == 0) { out[k++] = 0; i++; continue; }
        if (s[i] >= 0x80) { out[k++] = s[i] - 0x80; i++; continue; }   // octet 0x80+id : token special insere
        int p = 0, best = -1; i64 e = i + 1;
        for (i64 j = i; j < n && s[j] && s[j] < 0x80 && (p = ch[p][s[j] & 127]); j++) if (id[p] >= 0) { best = id[p]; e = j + 1; }
        if (best >= 0) out[k++] = best;
        i = e;
    }
    free(ch); free(id);
    return k;
}
