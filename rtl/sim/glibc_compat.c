/* glibc < 2.38 : symboles attendus par libgrt.a (GHDL de l'OSS CAD Suite) */
extern long strtol(const char*, char**, int); extern unsigned long strtoul(const char*, char**, int);
extern long long strtoll(const char*, char**, int); extern unsigned long long strtoull(const char*, char**, int);
long __isoc23_strtol(const char*s,char**e,int b){return strtol(s,e,b);}
unsigned long __isoc23_strtoul(const char*s,char**e,int b){return strtoul(s,e,b);}
long long __isoc23_strtoll(const char*s,char**e,int b){return strtoll(s,e,b);}
unsigned long long __isoc23_strtoull(const char*s,char**e,int b){return strtoull(s,e,b);}
