-- Coprocesseur de Karl v2 : 4 taches, une unite d'execution. Reference : karl/isa.py (jeu d'instructions et semantique).
-- Chargement : tokens 3 a 63 ; tout autre token (texte, <end>) ou un READ complet clot le programme.
-- A chaque tour (poll), les taches sont reprises dans l'ordre des emplacements jusqu'a leur prochaine attente ; tick (avec poll) : 0,1 s ecoule.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity coproc is
  port (clk : in std_logic; tok : in unsigned(8 downto 0); tok_v : in std_logic; abort : in std_logic;
        poll, tick : in std_logic; mix : in unsigned(15 downto 0);                            -- mix : alea ajoute a chaque chargement (0 en simulation)
        sw : in std_logic_vector(15 downto 0); btn : in std_logic_vector(4 downto 0);         -- synchronises, sans rebond
        led, seg : out std_logic_vector(15 downto 0); seg_on : out std_logic;
        g_cls, g_v : out std_logic; g_cmd : out std_logic_vector(23 downto 0); g_rdy : in std_logic;   -- g_cmd : forme x y l h couleur
        a_tok : out unsigned(8 downto 0); a_v : out std_logic; a_rdy : in std_logic;          -- reponse a READ, finie par <GOT>
        tasks : out std_logic_vector(3 downto 0); busy : out std_logic);
end entity;
architecture rtl of coproc is
  constant T_READ : natural := 3; constant T_GOT : natural := 4; constant T_STOP : natural := 8; constant T_OFF : natural := 33; constant T_SET : natural := 35; constant T_ADD : natural := 36; constant T_SUB : natural := 37;
  constant T_MUL : natural := 38; constant T_DIV : natural := 39; constant T_ROL : natural := 40; constant T_ROR : natural := 41; constant T_LED : natural := 42; constant T_LEDS : natural := 43; constant T_SW : natural := 44; constant T_SWS : natural := 45;
  constant T_BTN : natural := 46; constant T_SEG : natural := 47; constant T_TIME : natural := 48; constant T_RND : natural := 49; constant T_DRAW : natural := 54; constant T_CLS : natural := 55; constant T_LOOP : natural := 56; constant T_WAIT : natural := 57;
  constant T_TICK : natural := 58; constant T_WHEN : natural := 59; constant T_IF : natural := 60; constant T_ELSE : natural := 61; constant T_END : natural := 62; constant T_REP : natural := 63;
  subtype u16 is unsigned(15 downto 0); subtype u6 is unsigned(5 downto 0); subtype u7 is unsigned(6 downto 0);
  -- memoires distribuees : programmes (5 x 64 : 4 taches + chargement), variables, pile
  type pmem_t is array (0 to 319) of u6; signal pm : pmem_t := (others => (others => '0'));
  type vmem_t is array (0 to 15) of u16; signal vm : vmem_t := (others => (others => '0'));
  type smem_t is array (0 to 15) of unsigned(22 downto 0); signal sm : smem_t := (others => (others => '0'));   -- rep & pc & compte
  signal pwe, vwe, swe : std_logic := '0'; signal pwa : unsigned(8 downto 0) := (others => '0'); signal pwd : u6 := (others => '0'); signal vwa, swa : unsigned(3 downto 0) := (others => '0'); signal vwd : u16 := (others => '0'); signal swd : unsigned(22 downto 0) := (others => '0');
  -- chargement
  signal ll : u7 := (others => '0'); signal lm, pmk : std_logic_vector(17 downto 0) := (others => '0'); signal lloop, lreact, lread, lov, ploop, preact, pread, pov, pend : std_logic := '0'; signal plen : u7 := (others => '0');
  type own_t is (O_NO, O_DST, O_LIST, O_ONE); signal own : own_t := O_NO; signal olist : std_logic := '0'; signal rs : natural range 0 to 2 := 0;
  -- contexte des taches
  type a7_t is array (0 to 3) of u7; type a19_t is array (0 to 3) of unsigned(18 downto 0); type a3_t is array (0 to 3) of unsigned(2 downto 0); type am_t is array (0 to 3) of std_logic_vector(17 downto 0);
  signal kpc, klp, kln : a7_t := (others => (others => '0')); signal kwait : a19_t := (others => (others => '0')); signal ksp : a3_t := (others => (others => '0')); signal kmask : am_t := (others => (others => '0'));
  signal run, klv, kloop, kreact, kw, kold : std_logic_vector(3 downto 0) := "0000";
  -- execution
  type st_t is (I_IDLE, I_KILL, I_SLOT, I_COPY, I_COPY1, I_NEXT, I_RES, S_OP, V_0, V_DIG, V_IDX, V_RND, V_MUL, S_X, S_D1, S_D1L, S_D1M, S_D2, S_D2I, S_D2V, S_EX, S_MUL, S_DIV, S_WB, S_DRN, S_GPU, S_WAIT, S_REP, S_CMP, S_CMP2, S_IF, S_WHEN,
                S_SKIP, S_END, S_RD, S_RDI, S_YIELD, S_DEAD);
  signal st, ret, reti, retc : st_t := I_IDLE;
  signal s, vict : natural range 0 to 3 := 0; signal pc, lp, ln, wpc : u7 := (others => '0'); signal sp : unsigned(2 downto 0) := "000"; signal lv, fresh, w, old, ph, eof, one, rn, tr, yel, pops, rdp, rounds, tickf, tkr, done1, idxv : std_logic := '0';
  signal q, op, dst, c : u6 := (others => '0'); signal x, y, a : u16 := (others => '0'); signal i, di : unsigned(3 downto 0) := (others => '0'); signal n : natural range 0 to 63 := 0; signal dep : u6 := (others => '0'); signal spin : unsigned(10 downto 0) := (others => '0');
  signal wt : unsigned(18 downto 0) := (others => '0'); signal acc : unsigned(31 downto 0) := (others => '0'); signal lf : u16 := x"0001"; signal rds : natural range 0 to 3 := 0; signal neg : std_logic := '0'; signal top : unsigned(22 downto 0) := (others => '0');
  signal l : std_logic_vector(15 downto 0) := (others => '0'); signal sg, tm : u16 := (others => '0'); signal so : std_logic := '0'; signal t10 : natural range 0 to 9 := 0; signal gc : std_logic_vector(23 downto 0) := (others => '0'); signal gv, gcl : std_logic := '0';
  -- reponse
  type an_t is (A_NO, A_BCD, A_NEG, A_DIG, A_LIST, A_GOT); signal an : an_t := A_NO; signal astart, aempty, alist, av, nz : std_logic := '0'; signal ax : u16 := (others => '0'); signal bcd : unsigned(19 downto 0) := (others => '0'); signal ac : natural range 0 to 16 := 0; signal dn : natural range 0 to 5 := 0; signal at : u6 := (others => '0');
  function nib(t : u6) return boolean is begin return t(5 downto 4) = "01"; end function;
  function var(t : u6) return boolean is begin return t >= 50 and t <= 53; end function;
begin
  led <= l; seg <= std_logic_vector(sg); seg_on <= so; g_v <= gv; g_cls <= gcl; g_cmd <= gc; tasks <= run; a_v <= av; a_tok <= "000" & at;
  busy <= '0' when st = I_IDLE and pend = '0' and rounds = '0' and an = A_NO and astart = '0' and poll = '0' and av = '0' else '1';
  process (clk) begin if rising_edge(clk) then
    if pwe = '1' then pm(to_integer(pwa)) <= pwd; end if;
    if vwe = '1' then vm(to_integer(vwa)) <= vwd; end if;
    if swe = '1' then sm(to_integer(swa)) <= swd; end if;
  end if; end process;
  ---------------------------------------------------------------- execution
  process (clk)
    variable t : natural range 0 to 63; variable v, r : u16; variable b1 : std_logic_vector(15 downto 0); variable m33 : unsigned(16 downto 0); variable k : natural range 0 to 3; variable cl, dead : boolean; variable sa, sb : signed(15 downto 0); variable bc : unsigned(19 downto 0);
    procedure adv is begin pc <= pc + 1; ph <= '0'; end procedure;
    procedure jump(p : u7) is begin pc <= p; ph <= '0'; end procedure;
    procedure push(e : unsigned(22 downto 0)) is begin if sp = 4 then st <= S_DEAD; else swe <= '1'; swa <= to_unsigned(s, 2) & sp(1 downto 0); swd <= e; sp <= sp + 1; ph <= '0'; end if; end procedure;
  begin if rising_edge(clk) then
    pwe <= '0'; vwe <= '0'; swe <= '0'; astart <= '0'; aempty <= '0';
    if poll = '1' then rounds <= '1'; tickf <= tickf or tick; end if;
    if tick = '1' then if t10 = 9 then t10 <= 0; tm <= tm + 1; else t10 <= t10 + 1; end if; end if;
    if abort = '1' then rdp <= '0'; end if;
    if gv = '1' and g_rdy = '1' then gv <= '0'; end if;
    ------------------------------------------------ chargement des tokens
    if tok_v = '1' then
      t := to_integer(tok(5 downto 0)); cl := tok(8 downto 6) /= 0 or t < 3;
      if not cl then
        if ll(6) = '1' then lov <= '1'; else pwe <= '1'; pwa <= "100" & ll(5 downto 0); pwd <= tok(5 downto 0); ll <= ll + 1; end if;
        if t = T_LOOP then lloop <= '1'; end if;
        if t = T_WHEN or t = T_IF then lreact <= '1'; end if;
        if t = T_DRAW or t = T_CLS then lm(17) <= '1'; end if;
        own <= O_NO;
        case own is
          when O_DST => if t = T_LEDS then lm(15 downto 0) <= (others => '1'); elsif t = T_SEG then lm(16) <= '1'; elsif t = T_LED then if olist = '1' then own <= O_LIST; else own <= O_ONE; end if; end if;
          when O_LIST | O_ONE =>
            if nib(tok(5 downto 0)) then lm(t - 16) <= '1'; own <= own; elsif var(tok(5 downto 0)) then lm(15 downto 0) <= (others => '1'); own <= own; end if;
            if own = O_ONE then own <= O_NO; end if;
          when others => null;
        end case;
        if t >= 32 and t <= T_ROR then own <= O_DST; olist <= '0'; if t <= 34 then olist <= '1'; end if; end if;
        rs <= 0;
        if rs = 2 then cl := true; elsif rs = 1 then if t = T_LED or t = T_SW or t = T_BTN then rs <= 2; else cl := true; end if;
        elsif t = T_READ then rs <= 1; lread <= '1'; end if;
      end if;
      if cl then rs <= 0; own <= O_NO; if ll /= 0 or (tok(8 downto 6) = 0 and t >= 3) then pend <= '1'; end if; end if;
    end if;
    if pend = '1' and st = I_IDLE then                             -- fige la description du programme, libere le chargement
      plen <= ll; pmk <= lm; ploop <= lloop; preact <= lreact; pread <= lread; pov <= lov; ll <= (others => '0'); lm <= (others => '0'); lloop <= '0'; lreact <= '0'; lread <= '0'; lov <= '0';
    end if;
    ------------------------------------------------ lecture du programme : 2 cycles par token
    q <= pm(to_integer(to_unsigned(s, 3) & pc(5 downto 0))); eof <= '0'; if pc = ln then eof <= '1'; end if; ph <= '1';
    t := to_integer(q); v := vm(to_integer(to_unsigned(s, 2) & q(1 downto 0))); k := s; dead := false;
    case st is
      when I_IDLE => done1 <= '0'; if pend = '1' then pend <= '0'; st <= I_KILL; elsif rounds = '1' then rounds <= '0'; tkr <= tickf or (poll and tick); tickf <= '0'; s <= 0; st <= I_RES; end if;
      when I_KILL =>
        if pov = '1' then if pread = '1' then astart <= '1'; aempty <= '1'; end if; st <= I_IDLE;
        else for j in 0 to 3 loop if kloop(j) = '1' and kreact(j) = '0' and (kmask(j) and pmk) /= (17 downto 0 => '0') then run(j) <= '0'; end if; end loop; st <= I_SLOT; end if;
      when I_SLOT =>
        if run(0) = '0' then s <= 0; elsif run(1) = '0' then s <= 1; elsif run(2) = '0' then s <= 2; elsif run(3) = '0' then s <= 3; else s <= vict; vict <= (vict + 1) mod 4; end if;
        if (lf xor mix) /= 0 then lf <= lf xor mix; end if; n <= 0; st <= I_COPY;
      when I_COPY => op <= pm(256 + n); st <= I_COPY1;
      when I_COPY1 =>
        pwe <= '1'; pwa <= to_unsigned(s, 3) & to_unsigned(n, 6); pwd <= op;
        if n < 16 then vwe <= '1'; vwa <= to_unsigned(s, 2) & to_unsigned(n mod 4, 2); vwd <= (others => '0'); end if;
        if n = 63 then
          kpc(s) <= (others => '0'); klv(s) <= '0'; kln(s) <= plen; kwait(s) <= (others => '0'); ksp(s) <= "000"; kmask(s) <= pmk; kloop(s) <= ploop; kreact(s) <= preact; kw(s) <= '0'; run(s) <= '1'; done1 <= '1';
          rdp <= pread; rds <= s; tkr <= '0'; st <= I_RES;
        else n <= n + 1; st <= I_COPY; end if;
      when I_NEXT => if done1 = '1' or s = 3 then st <= I_IDLE; else s <= s + 1; st <= I_RES; end if;
      when I_RES =>                                                -- reprise de la tache s
        pc <= kpc(s); lp <= klp(s); lv <= klv(s); ln <= kln(s); sp <= ksp(s); w <= kw(s); old <= kold(s); wpc <= kpc(s); fresh <= '1'; spin <= (others => '0'); ph <= '0'; rn <= '0'; wt <= (others => '0');
        if run(s) = '0' then st <= I_NEXT;
        elsif kwait(s) /= 0 then if tkr = '1' then kwait(s) <= kwait(s) - 1; end if; if tkr = '1' and kwait(s) = 1 then st <= S_OP; else st <= I_NEXT; end if;
        elsif kw(s) = '1' then ret <= S_CMP; retc <= S_WHEN; st <= V_0;
        else st <= S_OP; end if;
      when S_YIELD => kpc(s) <= pc; klp(s) <= lp; klv(s) <= lv; ksp(s) <= sp; kw(s) <= w; kold(s) <= old; kwait(s) <= wt; st <= I_NEXT;
      when S_DEAD => run(s) <= '0'; if rdp = '1' and rds = s then astart <= '1'; aempty <= '1'; rdp <= '0'; end if; st <= I_NEXT;
      ---------------------------------------------- instruction
      when S_OP => wt <= (others => '0');
        if ph = '1' then
          if eof = '1' then
            if lv = '0' then dead := true; elsif fresh = '0' then st <= S_YIELD; else jump(lp); fresh <= '0'; sp <= "000"; end if;
          else
            adv; op <= q; n <= 0; ret <= S_X; rn <= '0';
            case t is
              when 32 | T_OFF | 34 => st <= S_D1;
              when T_SET to T_ROR => st <= S_D2;
              when T_DRAW => st <= V_IDX; reti <= S_DRN;
              when T_CLS => gcl <= '1'; gc <= (others => '0'); gv <= '1'; st <= S_GPU;
              when T_LOOP => lp <= pc + 1; lv <= '1'; fresh <= '0';
              when T_WAIT | T_TICK => st <= V_0; ret <= S_WAIT;
              when T_REP => st <= V_0; ret <= S_REP;
              when T_IF => st <= V_0; ret <= S_CMP; retc <= S_IF;
              when T_WHEN => st <= V_0; ret <= S_CMP; retc <= S_WHEN; wpc <= pc + 1;
              when T_ELSE => st <= S_SKIP; yel <= '0'; pops <= '1'; dep <= (others => '0');
              when T_END => st <= S_END; top <= sm(to_integer(to_unsigned(s, 2) & (sp(1 downto 0) - 1)));
              when T_STOP => for j in 0 to 3 loop if j /= s then run(j) <= '0'; end if; end loop;
              when T_READ => st <= S_RD;
              when others => dead := true;
            end case;
          end if;
        end if;
      ---------------------------------------------- valeur V dans x, puis ret
      when V_0 => if ph = '1' then
          if eof = '1' then dead := true;
          else adv; st <= ret; if rn = '1' then st <= V_RND; end if; n <= 0;
            if nib(q) then x <= resize(q(3 downto 0), 16); st <= V_DIG;
            elsif var(q) then x <= v;
            else case t is
              when T_LEDS => x <= unsigned(l); when T_SWS => x <= unsigned(sw); when T_SEG => x <= sg; when T_TIME => x <= tm;
              when T_LED | T_SW | T_BTN => dst <= q; idxv <= '1'; reti <= S_RDI; st <= V_IDX;
              when T_RND => rn <= '1'; st <= V_0; if rn = '1' then dead := true; end if;
              when others => dead := true; end case;
            end if;
          end if;
        end if;
      when V_DIG => if ph = '1' then
          if eof = '0' and nib(q) then adv; x <= resize(x * 10, 16) + resize(q(3 downto 0), 16); elsif rn = '1' then n <= 0; st <= V_RND; else st <= ret; end if;
        end if;
      when S_RDI =>                                                -- bit i d'un peripherique
        case to_integer(dst) is when T_LED => b1 := l; when T_SW => b1 := sw; when others => b1 := "00000000000" & btn; end case;
        x <= (others => '0'); x(0) <= b1(to_integer(i)); if rn = '1' then st <= V_RND; else st <= ret; end if;
      when V_RND =>                                                -- tirage 1..x : 16 pas de registre a decalage, puis produit
        rn <= '0'; if x(15) = '1' then x <= (others => '0'); end if;
        if lf(0) = '1' then lf <= ('0' & lf(15 downto 1)) xor x"B400"; else lf <= '0' & lf(15 downto 1); end if;
        if n = 15 then n <= 0; acc <= (others => '0'); st <= V_MUL; else n <= n + 1; end if;
      when V_MUL => if n = 0 then acc <= x"0000" & lf; n <= 1; elsif n = 17 then x <= acc(31 downto 16) + 1; st <= ret;
        else m33 := '0' & acc(31 downto 16); if acc(0) = '1' then m33 := m33 + x; end if; acc <= m33 & acc(15 downto 1); n <= n + 1; end if;
      when V_IDX => if ph = '1' then                               -- index sur un token dans i, puis reti
          if eof = '1' then dead := true; else adv; st <= reti; if nib(q) then i <= q(3 downto 0); elsif var(q) then i <= v(3 downto 0); else dead := true; end if; end if;
        end if;
      ---------------------------------------------- ON OFF TOG
      when S_D1 => if ph = '1' then
          if eof = '1' then dead := true; else adv;
            if t = T_LEDS then st <= S_OP; case to_integer(op) is when 32 => l <= (others => '1'); when T_OFF => l <= (others => '0'); when others => l <= not l; end case;
            elsif t = T_SEG and op = T_OFF then so <= '0'; sg <= (others => '0'); st <= S_OP;
            elsif t = T_LED then st <= V_IDX; reti <= S_D1L; else dead := true; end if;
          end if;
        end if;
      when S_D1L => case to_integer(op) is when 32 => l(to_integer(i)) <= '1'; when T_OFF => l(to_integer(i)) <= '0'; when others => l(to_integer(i)) <= not l(to_integer(i)); end case; st <= S_D1M;
      when S_D1M => if ph = '1' then if eof = '0' and (nib(q) or var(q)) then st <= V_IDX; else st <= S_OP; end if; end if;
      ---------------------------------------------- SET ADD SUB MUL DIV ROL ROR
      when S_D2 => if ph = '1' then
          if eof = '1' then dead := true; else adv; dst <= q; st <= S_D2V;
            if t = T_LED then st <= V_IDX; reti <= S_D2I; elsif t = T_LEDS then a <= unsigned(l); elsif t = T_SEG then a <= sg; elsif var(q) then a <= v; else dead := true; end if;
          end if;
        end if;
      when S_D2I => a <= (others => '0'); a(0) <= l(to_integer(i)); di <= i; st <= S_D2V;
      when S_D2V => c <= dst; if op = T_ROL or op = T_ROR then st <= S_EX; else ret <= S_EX; st <= V_0; end if;
      when S_EX => n <= 0; st <= S_WB;
        case to_integer(op) is
          when T_SET => null; when T_ADD => x <= a + x; when T_SUB => x <= a - x; when T_ROL => x <= a(14 downto 0) & a(15); when T_ROR => x <= a(0) & a(15 downto 1);
          when T_MUL => st <= S_MUL; acc <= x"0000" & a;
          when others => neg <= a(15) xor x(15); if a(15) = '1' then a <= 0 - a; end if; if x(15) = '1' then x <= 0 - x; end if; acc <= (others => '0'); if x /= 0 then st <= S_DIV; end if;
        end case;
      when S_MUL => if n = 16 then x <= acc(15 downto 0); st <= S_WB; else m33 := '0' & acc(31 downto 16); if acc(0) = '1' then m33 := m33 + x; end if; acc <= m33 & acc(15 downto 1); n <= n + 1; end if;
      when S_DIV => if n = 16 then if neg = '1' then x <= 0 - a; else x <= a; end if; st <= S_WB;
        else m33 := acc(15 downto 0) & a(15); if m33 >= x then m33 := m33 - x; a <= a(14 downto 0) & '1'; else a <= a(14 downto 0) & '0'; end if; acc(15 downto 0) <= m33(15 downto 0); n <= n + 1; end if;
      when S_WB => st <= S_OP;
        if c = T_LED then l(to_integer(di)) <= '0'; if x /= 0 then l(to_integer(di)) <= '1'; end if;
        elsif c = T_LEDS then l <= std_logic_vector(x); elsif c = T_SEG then sg <= x; so <= '1'; else vwe <= '1'; vwa <= to_unsigned(s, 2) & c(1 downto 0); vwd <= x; end if;
      ---------------------------------------------- GPU
      when S_DRN => gc <= gc(19 downto 0) & std_logic_vector(i); if n = 5 then gcl <= '0'; gv <= '1'; st <= S_GPU; else n <= n + 1; st <= V_IDX; end if;
      when S_GPU => if gv = '1' and g_rdy = '1' then st <= S_OP; end if;
      ---------------------------------------------- controle
      when S_WAIT => st <= S_OP; if x(15) = '0' and x /= 0 then st <= S_YIELD; if op = T_WAIT then wt <= resize(x * 10, 19); else wt <= resize(x, 19); end if; end if;
      when S_REP => if x(15) = '0' and x /= 0 then st <= S_OP; push('1' & pc(5 downto 0) & x); else st <= S_SKIP; yel <= '0'; pops <= '0'; dep <= (others => '0'); end if;
      when S_CMP => y <= x; if ph = '1' then
          if eof = '0' and t >= 5 and t <= 7 then adv; c <= q; ret <= S_CMP2; st <= V_0; else tr <= '0'; if x /= 0 then tr <= '1'; end if; st <= retc; end if;
        end if;
      when S_CMP2 => tr <= '0'; sa := signed(y); sb := signed(x); if (c = 5 and sa = sb) or (c = 6 and sa < sb) or (c = 7 and sa > sb) then tr <= '1'; end if; st <= retc;
      when S_IF => if tr = '1' then st <= S_OP; push((22 downto 0 => '0')); else st <= S_SKIP; yel <= '1'; pops <= '0'; dep <= (others => '0'); end if;
      when S_WHEN => if w = '1' and tr = '1' and old = '0' then w <= '0'; st <= S_OP; else w <= '1'; old <= tr; jump(wpc); st <= S_YIELD; end if;
      when S_SKIP => if ph = '1' then
          if eof = '1' then st <= S_OP; if pops = '1' and sp /= 0 then sp <= sp - 1; end if;
          else adv;
            if t = T_IF or t = T_REP then dep <= dep + 1;
            elsif t = T_END then if dep = 0 then st <= S_OP; if pops = '1' and sp /= 0 then sp <= sp - 1; end if; else dep <= dep - 1; end if;
            elsif t = T_ELSE and yel = '1' and dep = 0 then st <= S_OP; push((22 downto 0 => '0')); end if;
          end if;
        end if;
      when S_END => st <= S_OP;
        if sp = 0 then dead := true;
        elsif top(22) = '1' and top(15 downto 0) /= 1 then
          swe <= '1'; swa <= to_unsigned(s, 2) & (sp(1 downto 0) - 1); swd <= top(22 downto 16) & (top(15 downto 0) - 1); jump('0' & top(21 downto 16)); spin <= spin + 1; if spin = 1023 then st <= S_YIELD; end if;
        else sp <= sp - 1; end if;
      ---------------------------------------------- READ
      when S_RD => if ph = '1' then
          if eof = '1' then dead := true; else adv; ret <= S_X; st <= S_X; dst <= q; rn <= '0';
            if var(q) then x <= v; else case t is when T_LEDS => x <= unsigned(l); when T_SWS => x <= unsigned(sw); when T_SEG => x <= sg; when T_TIME => x <= tm; when T_LED | T_SW | T_BTN => st <= V_IDX; reti <= S_RDI; when others => dead := true; end case; end if;
          end if;
        end if;
      when S_X => st <= S_OP; if rdp = '1' and rds = s then rdp <= '0'; astart <= '1'; end if;
    end case;
    if dead then st <= S_DEAD; end if;
    ------------------------------------------------ reponse a READ
    if astart = '1' then ax <= x; alist <= '0'; if dst = T_LEDS or dst = T_SWS then alist <= '1'; end if; ac <= 0; nz <= '0'; bcd <= (others => '0'); an <= A_BCD; if aempty = '1' then an <= A_GOT; end if;
    elsif abort = '1' then an <= A_NO; av <= '0';
    elsif av = '1' then if a_rdy = '1' then av <= '0'; if at = T_GOT then an <= A_NO; end if; end if;
    else case an is
      when A_NO => null;
      when A_BCD => if alist = '1' then an <= A_LIST; elsif ax(15) = '1' and ac = 0 then ax <= 0 - ax; ac <= 1; an <= A_NEG; else an <= A_DIG; ac <= 0; end if;
      when A_NEG => at <= to_unsigned(T_SUB, 6); av <= '1'; ac <= 0; an <= A_DIG;
      when A_DIG =>
        if ac < 16 then                                            -- binaire vers decimal : ajoute 3 puis decale
          bc := bcd; for d in 0 to 4 loop if bc(4 * d + 3 downto 4 * d) >= 5 then bc(4 * d + 3 downto 4 * d) := bc(4 * d + 3 downto 4 * d) + 3; end if; end loop;
          bcd <= bc(18 downto 0) & ax(15); ax <= ax(14 downto 0) & '0'; ac <= ac + 1; dn <= 0; nz <= '0';
        else                                                       -- chiffres sans zeros de tete
          bcd <= bcd(15 downto 0) & "0000"; dn <= dn + 1;
          if bcd(19 downto 16) /= 0 or nz = '1' or dn = 4 then at <= "01" & bcd(19 downto 16); av <= '1'; nz <= '1'; end if;
          if dn = 4 then an <= A_GOT; end if;
        end if;
      when A_LIST => if ac = 16 then an <= A_GOT; else ac <= ac + 1; ax <= '0' & ax(15 downto 1); if ax(0) = '1' then at <= "01" & to_unsigned(ac, 4); av <= '1'; end if; end if;
      when A_GOT => at <= to_unsigned(T_GOT, 6); av <= '1';
    end case; end if;
  end if; end process;
end architecture;
