-- Coeur d'inference de Karl : un token entre, (option) le token suivant sort. Reproduit IntKarl (karl/quant.py) au bit pres.
-- Tout est sequentiel : la flash (4 clk/octet) fixe le debit, le reste coute < 1 %.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use work.rom_pkg.all; use work.su_pkg.all;
entity karl_core is
  generic (LAYERS : positive := 6; BASE : natural := 16#220000#;
           BOOT_WAIT : positive := 2097152);   -- 21 ms : CCLK n'est cede a l'utilisateur qu'apres la fin de la configuration
  port (clk : in std_logic;
        clear : in std_logic;                                  -- oublie le contexte (pris en compte au repos)
        greedy : in std_logic; seed : in unsigned(15 downto 0) := (others => '0');   -- seed : melange au generateur aleatoire a chaque clear
        voc_we : out std_logic; voc_d : out std_logic_vector(7 downto 0);
        tok : in unsigned(8 downto 0); tok_sample, tok_valid : in std_logic; tok_ready : out std_logic;
        out_tok : out unsigned(8 downto 0); out_valid : out std_logic;
        fl_start, fl_stop : out std_logic; fl_addr : out unsigned(23 downto 0);
        s_data : in std_logic_vector(7 downto 0); s_valid : in std_logic; s_ready : out std_logic;
        dbg_we : out std_logic; dbg_sel : out std_logic_vector(3 downto 0); dbg_addr : out unsigned(9 downto 0); dbg_data : out signed(31 downto 0));
end entity;
architecture rtl of karl_core is
  constant A_LAYERS : natural := BASE + 16#3000#;
  constant A_EMB    : natural := A_LAYERS + LAYERS * 278528;
  type st_t is (S_BOOT0, S_BOOT, S_VOC, S_CLR, S_IDLE, S_EMB_LOAD, S_EMB_MUL, S_STEP, S_DRAIN,
                S_NSUM, S_NWAIT, S_NORMALIZE, S_LUT, S_NMUL, S_MV0, S_MV, S_ROPE, S_COPYK,
                S_SCORE, S_SOFT, S_WSUM, S_WWAIT, S_WOUT, S_PHASE);
  signal st, ret : st_t := S_BOOT0;
  signal dr : unsigned(4 downto 0) := (others => '0');
  signal step : natural range 0 to 15 := 0;
  signal layer : natural range 0 to 7 := 0;
  signal n : unsigned(9 downto 0) := (others => '0');
  signal bw : natural range 0 to 2097152 := 0;
  signal sample : std_logic := '0';
  signal slot : unsigned(6 downto 0) := (others => '0');       -- case du KV cache pour ce token
  signal last_slot : unsigned(6 downto 0) := (others => '0');  -- derniere case valide
  signal wrapped : std_logic := '0';
  -- parametres (M, decalage) charges depuis la flash
  type par_t is array (0 to 63) of std_logic_vector(22 downto 0);
  signal par : par_t := (others => (others => '0'));
  signal par_a : unsigned(5 downto 0) := (others => '0'); signal par_q : std_logic_vector(22 downto 0) := (others => '0');
  signal pm : signed(17 downto 0); signal ps : unsigned(5 downto 0);
  signal word : std_logic_vector(23 downto 0) := (others => '0');
  signal gain : unsigned(2 downto 0) := (others => '0');
  -- memoires vecteurs
  signal x_we, h_we, t_we, qm_we, kw_we, vw_we : std_logic := '0';
  signal x_wa, x_ra : unsigned(7 downto 0) := (others => '0'); signal x_wd, x_rd : std_logic_vector(15 downto 0) := (others => '0');
  signal h_wa, h_ra : unsigned(9 downto 0) := (others => '0'); signal h_wd, h_rd : std_logic_vector(11 downto 0) := (others => '0');
  signal t_wa, t_ra : unsigned(8 downto 0) := (others => '0'); signal t_wd, t_rd : std_logic_vector(15 downto 0) := (others => '0');
  type lane8_t is array (0 to 7) of std_logic_vector(7 downto 0);
  signal qm_q : lane8_t; signal qm_wl : std_logic_vector(7 downto 0) := (others => '0');
  signal qm_wa, qm_ra : unsigned(5 downto 0) := (others => '0'); signal qm_wd : std_logic_vector(7 downto 0) := (others => '0');
  signal kv_wa, kv_ra : unsigned(9 downto 0) := (others => '0'); signal kv_wd, vpack : std_logic_vector(63 downto 0) := (others => '0');
  type bank_t is array (0 to 2*LAYERS-1) of std_logic_vector(63 downto 0);
  signal bank_q : bank_t; signal bank_we : std_logic_vector(0 to 2*LAYERS-1);
  signal kv_isv : std_logic := '0';
  signal copy_v, copy_v1 : std_logic := '0'; signal copy_w, copy_w1 : unsigned(2 downto 0) := (others => '0');
  -- tables
  signal rs_a, re_a, co_a, gu_a : unsigned(9 downto 0) := (others => '0'); signal rs_q, re_q, co_q, gu_q : signed(17 downto 0);
  type ph_t is array (0 to 31) of unsigned(15 downto 0); signal ph : ph_t := (others => (others => '0'));
  -- unite scalaire ; tag = destination(4) & adresse(10)
  signal su_v, su_f, su_l, su_r : std_logic := '0'; signal su_a : signed(24 downto 0) := (others => '0'); signal su_b : signed(17 downto 0) := (others => '0');
  signal su_s : unsigned(5 downto 0) := "000001"; signal su_c : std_logic_vector(2 downto 0) := "000"; signal su_t : std_logic_vector(13 downto 0) := (others => '0');
  signal raw : signed(47 downto 0); signal raw_v, r_v : std_logic; signal r : signed(24 downto 0); signal r_t : std_logic_vector(13 downto 0);
  constant D_X : std_logic_vector(3 downto 0) := x"0"; constant D_XADD : std_logic_vector(3 downto 0) := x"1"; constant D_H : std_logic_vector(3 downto 0) := x"2";
  constant D_T : std_logic_vector(3 downto 0) := x"3"; constant D_QM : std_logic_vector(3 downto 0) := x"4"; constant D_V : std_logic_vector(3 downto 0) := x"5";
  constant D_U : std_logic_vector(3 downto 0) := x"6"; constant D_SOFT : std_logic_vector(3 downto 0) := x"7"; constant D_CLS : std_logic_vector(3 downto 0) := x"8";
  constant D_NONE : std_logic_vector(3 downto 0) := x"F";
  -- pipeline de lecture de x (norme)
  signal i0_v, i1_v, i0_m, i1_m : std_logic := '0'; signal i0_n, i1_n : unsigned(7 downto 0) := (others => '0');
  signal rsv : signed(17 downto 0) := (others => '0'); signal nsh : unsigned(5 downto 0) := (others => '0');
  signal nv : unsigned(39 downto 0) := (others => '0'); signal nl : unsigned(5 downto 0) := (others => '0'); signal n_is_e : std_logic := '0';
  -- matvec
  signal mv_start, mv_busy, mv_ready, mv_seen, yv, yv1 : std_logic := '0'; signal mv_g : unsigned(4 downto 0) := (others => '0'); signal mv_rows, mv_xa : unsigned(9 downto 0) := (others => '0');
  signal mv_base : std_logic := '0'; signal yd : signed(31 downto 0); signal yr, yr1 : unsigned(9 downto 0) := (others => '0');
  signal cn : unsigned(2 downto 0) := (others => '0');
  signal mv_dst : std_logic_vector(3 downto 0) := (others => '0');
  -- embedding
  type nb_t is array (0 to 15) of std_logic_vector(7 downto 0); signal nb : nb_t := (others => (others => '0'));
  signal eg : unsigned(2 downto 0) := (others => '0'); signal esc : signed(7 downto 0) := (others => '0');
  signal m0_v, m1_v : std_logic := '0'; signal m0_n : signed(3 downto 0) := (others => '0'); signal m1_p : signed(11 downto 0) := (others => '0'); signal m0_a, m1_a : unsigned(7 downto 0) := (others => '0');
  -- RoPE
  signal rv : unsigned(2 downto 0) := (others => '0'); signal ri : unsigned(4 downto 0) := (others => '0'); signal rk : unsigned(2 downto 0) := (others => '0');
  signal phq : unsigned(9 downto 0) := (others => '0'); signal phr, phs, pha : unsigned(15 downto 0) := (others => '0');
  signal ra, rb : signed(16 downto 0) := (others => '0'); signal rc, rsn : signed(17 downto 0) := (others => '0');
  -- attention
  signal head : unsigned(1 downto 0) := (others => '0'); signal j, sj : unsigned(6 downto 0) := (others => '0'); signal w : unsigned(2 downto 0) := (others => '0');
  type la_t is record v, f, l : std_logic; end record; type la_a is array (0 to 8) of la_t;
  signal la : la_a := (others => ('0', '0', '0'));
  type acc_t is array (0 to 7) of signed(47 downto 0); signal acc : acc_t;
  type l8_t is array (0 to 7) of signed(7 downto 0); type l18_t is array (0 to 7) of signed(17 downto 0);
  signal ln_a : l8_t := (others => (others => '0')); signal ln_b : l18_t := (others => (others => '0'));
  type t1_t is array (0 to 3) of signed(21 downto 0); signal t1 : t1_t := (others => (others => '0')); type t2_t is array (0 to 1) of signed(21 downto 0); signal t2 : t2_t := (others => (others => '0'));
  signal t3, smax : signed(21 downto 0) := (others => '0');
  signal sm_we, em_we : std_logic := '0'; signal sm_wa, sm_ra, em_wa, em_ra : unsigned(6 downto 0) := (others => '0');
  signal sm_wd, sm_q : std_logic_vector(21 downto 0) := (others => '0'); signal em_wd, em_q : std_logic_vector(15 downto 0) := (others => '0');
  signal b0_v, b1_v : std_logic := '0'; signal b0_j, b1_j : unsigned(6 downto 0) := (others => '0');
  signal e1_v, e2_v, e1_z, e2_z : std_logic := '0'; signal e1_s, e2_s : unsigned(3 downto 0) := (others => '0'); signal e1_j, e2_j : unsigned(6 downto 0) := (others => '0');
  signal esum : unsigned(23 downto 0) := (others => '0'); signal recip : signed(17 downto 0) := (others => '0'); signal osh : unsigned(5 downto 0) := (others => '0');
  signal wl : unsigned(2 downto 0) := (others => '0');
  -- echantillonnage
  signal rnd : unsigned(31 downto 0) := x"2545F491"; signal best : signed(31 downto 0) := (others => '0'); signal best_i : unsigned(8 downto 0) := (others => '0');
  function sat25(y : signed(31 downto 0)) return signed is begin
    if y(31 downto 26) = "000000" or y(31 downto 26) = "111111" then return y(26 downto 2);
    elsif y(31) = '1' then return to_signed(-16777216, 25); else return to_signed(16777215, 25); end if; end function;
begin
  u_x : entity work.ram_sdp generic map (AW => 8, DW => 16) port map (clk, x_we, x_wa, x_wd, x_ra, x_rd);
  u_h : entity work.ram_sdp generic map (AW => 10, DW => 12) port map (clk, h_we, h_wa, h_wd, h_ra, h_rd);
  u_t : entity work.ram_sdp generic map (AW => 9, DW => 16) port map (clk, t_we, t_wa, t_wd, t_ra, t_rd);
  u_s : entity work.ram_sdp generic map (AW => 7, DW => 22) port map (clk, sm_we, sm_wa, sm_wd, sm_ra, sm_q);
  u_e : entity work.ram_sdp generic map (AW => 7, DW => 16) port map (clk, em_we, em_wa, em_wd, em_ra, em_q);
  g_q : for l in 0 to 7 generate
    u : entity work.ram_sdp generic map (AW => 6, DW => 8) port map (clk, qm_wl(l), qm_wa, qm_wd, qm_ra, qm_q(l));
    m : entity work.dsp_macc port map (clk => clk, valid => la(2).v, first => la(2).f, a => resize(ln_a(l), 25), b => ln_b(l), p => acc(l));
  end generate;
  g_kv : for b in 0 to 2*LAYERS-1 generate
    u : entity work.ram_sdp generic map (AW => 10, DW => 64) port map (clk, bank_we(b), kv_wa, kv_wd, kv_ra, bank_q(b));
    bank_we(b) <= '1' when layer = b / 2 and ((kw_we = '1' and b mod 2 = 0) or (vw_we = '1' and b mod 2 = 1)) else '0';
  end generate;
  u_rs : entity work.rom_sync generic map (T => ROM_RSQRT) port map (clk, rs_a, rs_q);
  u_re : entity work.rom_sync generic map (T => ROM_RECIP_EXP) port map (clk, re_a, re_q);
  u_co : entity work.rom_sync generic map (T => ROM_COS) port map (clk, co_a, co_q);
  u_gu : entity work.rom_sync generic map (T => ROM_GUMBEL) port map (clk, gu_a, gu_q);
  u_su : entity work.scalar_unit port map (clk => clk, v => su_v, first => su_f, last => su_l, rnd => su_r, a => su_a, b => su_b, sh => su_s, clip => su_c, tag => su_t,
    raw => raw, raw_v => raw_v, q => r, q_v => r_v, q_tag => r_t);
  u_mv : entity work.matvec port map (clk => clk, start => mv_start, groups => mv_g, rows => mv_rows, busy => mv_busy, s_data => s_data, s_valid => s_valid, s_ready => mv_ready,
    x_addr => mv_xa, x_data => signed(h_rd), y_data => yd, y_valid => yv);
  h_ra <= mv_xa + 256 when mv_base = '1' else mv_xa;
  s_ready <= '1' when st = S_BOOT or st = S_VOC or st = S_EMB_LOAD else mv_ready;
  tok_ready <= '1' when st = S_IDLE and clear = '0' else '0';
  pm <= signed('0' & par_q(16 downto 0)); ps <= unsigned(par_q(22 downto 17));

  process (clk)
    variable a17 : signed(17 downto 0); variable z : signed(31 downto 0); variable xs : signed(25 downto 0); 
    variable nib : signed(3 downto 0); variable x32 : unsigned(31 downto 0); variable ev : unsigned(15 downto 0); variable bq : std_logic_vector(63 downto 0);
    procedure su(a : signed; b : signed(17 downto 0); f, l : std_logic; s : unsigned(5 downto 0); rn : std_logic; c : std_logic_vector(2 downto 0); d : std_logic_vector(3 downto 0); ad : unsigned(9 downto 0)) is
    begin su_v <= '1'; su_a <= resize(a, 25); su_b <= b; su_f <= f; su_l <= l; su_s <= s; su_r <= rn; su_c <= c; su_t <= d & std_logic_vector(ad); end procedure;
    procedure drain(nxt : st_t) is begin st <= S_DRAIN; ret <= nxt; dr <= (others => '1'); end procedure;
  begin if rising_edge(clk) then
    fl_start <= '0'; fl_stop <= '0'; voc_we <= '0'; mv_start <= '0'; out_valid <= '0'; su_v <= '0';
    x_we <= '0'; h_we <= '0'; t_we <= '0'; qm_wl <= (others => '0'); kw_we <= '0'; vw_we <= '0'; sm_we <= '0'; em_we <= '0'; dbg_we <= '0';
    i0_v <= '0'; m0_v <= '0'; b0_v <= '0'; copy_v <= '0'; la(0) <= ('0', '0', '0');
    par_q <= par(to_integer(par_a));

    ------------------------------------------------------------ sequenceur
    case st is
      when S_BOOT0 =>                                            -- attend que le lecteur de flash soit pret
        bw <= bw + 1; n <= (others => '0'); if bw = BOOT_WAIT - 1 then bw <= 0; fl_start <= '1'; fl_addr <= to_unsigned(BASE, 24); st <= S_BOOT; n <= (others => '0'); end if;
      when S_BOOT =>                                             -- 64 mots : M (bits 16..0), decalage (bits 29..24)
        if s_valid = '1' and fl_start = '0' then
          n <= n + 1; word <= s_data & word(23 downto 8);
          if n(1 downto 0) = 3 then par(to_integer(n(7 downto 2))) <= s_data(5 downto 0) & word(16 downto 0); end if;
          if n = 255 then                                        -- mot 63 = signature ; sinon on relit
            fl_stop <= '1'; n <= (others => '0');
            if s_data = x"2A" and word(16 downto 0) = "0" & x"5A5A" then st <= S_VOC; fl_stop <= '0'; fl_start <= '1'; fl_addr <= to_unsigned(BASE + 16#1000#, 24); else st <= S_BOOT0; end if;
          end if;
        end if;
      when S_VOC =>                                              -- vocabulaire : 512 x 9 octets, vers le terminal
        if s_valid = '1' and fl_start = '0' then voc_we <= '1'; voc_d <= s_data; bw <= bw + 1; if bw = 4607 then bw <= 0; fl_stop <= '1'; st <= S_CLR; end if; end if;
      when S_CLR =>
        ph(to_integer(n(4 downto 0))) <= (others => '0'); n <= n + 1; slot <= (others => '0'); wrapped <= '0';
        if n = 31 then st <= S_IDLE; n <= (others => '0'); end if;
      when S_IDLE =>
        n <= (others => '0'); eg <= (others => '0'); layer <= 0; step <= 0; par_a <= to_unsigned(48, 6);
        last_slot <= slot; if wrapped = '1' then last_slot <= (others => '1'); end if;
        if clear = '1' then st <= S_CLR; rnd(15 downto 0) <= rnd(15 downto 0) xor seed;
        elsif tok_valid = '1' then
          sample <= tok_sample; fl_start <= '1'; fl_addr <= to_unsigned(A_EMB, 24) + (tok & "0000000") + (tok & "000"); st <= S_EMB_LOAD;
        end if;

      when S_EMB_LOAD =>                                         -- 16 octets de poids puis l'echelle
        if s_valid = '1' and fl_start = '0' then
          n <= n + 1; if n < 16 then nb(to_integer(n(3 downto 0))) <= s_data; end if;
          if n = 16 then esc <= signed(s_data); n <= (others => '0'); st <= S_EMB_MUL; end if;
        end if;
      when S_EMB_MUL =>
        if n(0) = '0' then nib := signed(nb(to_integer(n(4 downto 1)))(7 downto 4)); else nib := signed(nb(to_integer(n(4 downto 1)))(3 downto 0)); end if;
        m0_v <= '1'; m0_n <= nib; m0_a <= eg & n(4 downto 0);
        n <= n + 1;
        if n = 31 then n <= (others => '0'); eg <= eg + 1; st <= S_EMB_LOAD;
          if eg = 7 then fl_start <= '1'; fl_addr <= to_unsigned(A_LAYERS, 24); drain(S_STEP); end if;
        end if;

      when S_DRAIN => dr <= dr - 1; if dr = 0 then st <= ret; n <= (others => '0'); end if;

      when S_STEP =>
        n <= (others => '0'); mv_base <= '0'; mv_g <= to_unsigned(8, 5); mv_rows <= to_unsigned(256, 10); yr <= (others => '0'); step <= step + 1;
        par_a <= to_unsigned(layer, 3) & "000";
        case step is
          when 0 | 7 | 10 => st <= S_NSUM;
          when 1 => mv_dst <= D_T; st <= S_MV0;
          when 2 => mv_dst <= D_T; yr <= to_unsigned(256, 10); mv_rows <= to_unsigned(64, 10); par_a(2 downto 0) <= "001"; st <= S_MV0;
          when 3 => mv_dst <= D_V; mv_rows <= to_unsigned(64, 10); par_a(2 downto 0) <= "010"; st <= S_MV0;
          when 4 => rv <= (others => '0'); ri <= (others => '0'); rk <= (others => '0'); st <= S_ROPE;
          when 5 => head <= (others => '0'); par_a(2 downto 0) <= "111"; st <= S_DRAIN; ret <= S_SCORE; dr <= "00011"; j <= (others => '0'); w <= (others => '0');
          when 6 => mv_dst <= D_XADD; par_a(2 downto 0) <= "011"; st <= S_MV0;
          when 8 => mv_dst <= D_U; mv_rows <= to_unsigned(704, 10); par_a(2 downto 0) <= "100"; st <= S_MV0;
          when 9 => mv_dst <= D_XADD; mv_g <= to_unsigned(22, 5); mv_base <= '1'; par_a(2 downto 0) <= "101"; st <= S_MV0;
          when 11 => mv_dst <= D_CLS; mv_rows <= to_unsigned(512, 10); par_a <= to_unsigned(49, 6); st <= S_MV0;
          when others => st <= S_PHASE; n <= (others => '0');
        end case;

      ---------------------------------------------------------- norme
      when S_NSUM => x_ra <= n(7 downto 0); i0_v <= '1'; i0_m <= '0'; i0_n <= n(7 downto 0); n <= n + 1; if n = 255 then st <= S_NWAIT; end if;
      when S_NWAIT => if raw_v = '1' then nv <= unsigned(raw(39 downto 0)); if raw(39 downto 0) = 0 then nv(0) <= '1'; end if; nl <= to_unsigned(39, 6); n_is_e <= '0'; st <= S_NORMALIZE; end if;
      when S_NORMALIZE =>                                        -- bit de poids fort amene en 39, un bit par cycle
        if nv(39) = '0' then nv <= nv(38 downto 0) & '0'; nl <= nl - 1;
        else
          if nl(0) = '1' then rs_a <= nv(39 downto 30); else rs_a <= '0' & nv(39 downto 31); end if;
          if n_is_e = '1' then re_a <= '0' & nv(38 downto 30); end if;
          nsh <= 5 + ('0' & nl(5 downto 1)); osh <= 10 + nl - gain; st <= S_LUT; n <= (others => '0');
        end if;
      when S_LUT => n <= n + 1; rsv <= rs_q; recip <= re_q;
        if n = 3 then n <= (others => '0'); if n_is_e = '1' then st <= S_WSUM; j <= (others => '0'); w <= (others => '0'); else st <= S_NMUL; end if; end if;
      when S_NMUL => x_ra <= n(7 downto 0); i0_v <= '1'; i0_m <= '1'; i0_n <= n(7 downto 0); n <= n + 1; if n = 255 then drain(S_STEP); end if;

      ---------------------------------------------------------- produit matrice-vecteur (la suite : "sorties du matvec")
      when S_MV0 => mv_start <= '1'; mv_seen <= '0'; st <= S_MV;
      when S_MV => if mv_busy = '1' then mv_seen <= '1'; elsif mv_seen = '1' then drain(S_STEP);
          if step = 10 and layer /= LAYERS - 1 then layer <= layer + 1; step <= 0; end if;
          if step = 10 and layer = LAYERS - 1 and sample = '0' then step <= 12; end if;   -- pas de classifieur pour un token de prompt
        end if;

      ---------------------------------------------------------- RoPE : 8 cycles par paire
      when S_ROPE =>
        rk <= rk + 1; phq <= resize(shift_right(ph(to_integer(ri)) + 32, 6), 10);   -- valable des rk = 1
        case to_integer(rk) is
          when 0 => t_ra <= rv & '0' & ri;
          when 1 => co_a <= phq; t_ra <= rv & '1' & ri;
          when 2 => co_a <= phq - 256; ra <= resize(signed(t_rd), 17);
          when 3 => rc <= co_q; rb <= resize(signed(t_rd), 17);
          when 4 => rsn <= co_q; su(ra, rc, '1', '0', to_unsigned(18, 6), '1', C_S8, D_NONE, (others => '0'));
          when 5 => su(-rb, rsn, '0', '1', to_unsigned(18, 6), '1', C_S8, D_QM, resize(rv & '0' & ri, 10));
          when 6 => su(ra, rsn, '1', '0', to_unsigned(18, 6), '1', C_S8, D_NONE, (others => '0'));
          when others => su(rb, rc, '0', '1', to_unsigned(18, 6), '1', C_S8, D_QM, resize(rv & '1' & ri, 10));
            ri <= ri + 1; if ri = 31 then rv <= rv + 1; if rv = 4 then drain(S_COPYK); end if; end if;
        end case;
      when S_COPYK => qm_ra <= "100" & n(2 downto 0); copy_v <= '1'; copy_w <= n(2 downto 0); n <= n + 1; if n = 7 then drain(S_STEP); end if;

      ---------------------------------------------------------- attention, une tete a la fois
      when S_SCORE =>                                            -- q . k pour chaque case valide
        gain <= unsigned(par_q(19 downto 17)) when par_a(2 downto 0) = "111" else gain;
        par_a(2 downto 0) <= "110"; kv_isv <= '0'; esum <= (others => '0');
        kv_ra <= j & w; qm_ra <= '0' & head & w; la(0).v <= '1'; la(0).f <= '1' when w = 0 else '0'; la(0).l <= '1' when w = 7 else '0';
        if j = 0 and w = 0 then smax <= to_signed(-2097152, 22); sj <= (others => '0'); end if;
        w <= w + 1; if w = 7 then j <= j + 1; if j = last_slot then j <= (others => '0'); drain(S_SOFT); end if; end if;
      when S_SOFT =>                                             -- exp2(-(max - score) * M >> s)
        sm_ra <= j; b0_v <= '1'; b0_j <= j; j <= j + 1;
        if j = last_slot then st <= S_DRAIN; ret <= S_WWAIT; dr <= "11111"; w <= (others => '0'); wl <= (others => '0'); n_is_e <= '1'; end if;
      when S_WWAIT =>                                            -- 1re fois : normalise la somme ; ensuite : attend les accumulateurs
        if n_is_e = '1' and recip = 0 then nv <= resize(esum, 40); nl <= to_unsigned(39, 6); st <= S_NORMALIZE; else st <= S_WOUT; end if;
      when S_WSUM =>                                             -- somme ponderee des v, 8 dimensions a la fois
        kv_isv <= '1'; kv_ra <= j & w; em_ra <= j; la(0).v <= '1'; la(0).f <= '1' when j = 0 else '0'; la(0).l <= '0';
        j <= j + 1; if j = last_slot then j <= (others => '0'); st <= S_DRAIN; ret <= S_WWAIT; dr <= "00111"; end if;
      when S_WOUT =>
        su(acc(to_integer(wl))(30 downto 6), recip, '1', '1', osh, '1', C_S8, D_H, "00" & head & w & wl);
        wl <= wl + 1;
        if wl = 7 then w <= w + 1; st <= S_WSUM;
          if w = 7 then n_is_e <= '0'; recip <= (others => '0'); head <= head + 1; j <= (others => '0'); w <= (others => '0'); if head = 3 then drain(S_STEP); else st <= S_SCORE; end if; end if;
        end if;

      when S_PHASE =>                                            -- fin du token : position suivante
        n <= n + 1; phr <= ph(to_integer(n(6 downto 2))); phs <= to_unsigned(ROPE_STEP(to_integer(n(6 downto 2))), 16); pha <= phr + phs;
        if n(1 downto 0) = 3 then ph(to_integer(n(6 downto 2))) <= pha; end if;                   -- 4 cycles par phase (timing)
        if n = 127 then st <= S_IDLE; fl_stop <= '1'; slot <= slot + 1; if slot = 127 then wrapped <= '1'; end if;
          if sample = '1' then out_valid <= '1'; out_tok <= best_i; end if; end if;
    end case;
    if st = S_STEP and step = 5 then recip <= (others => '0'); end if;

    ------------------------------------------------------------ embedding : poids * echelle en deux etapes (timing)
    m1_v <= m0_v; m1_a <= m0_a; m1_p <= m0_n * esc;
    if m1_v = '1' then su(m1_p, pm, '1', '1', ps, '1', C_S16, D_X, "00" & m1_a); end if;

    ------------------------------------------------------------ lecture de x -> unite scalaire
    i1_v <= i0_v; i1_m <= i0_m; i1_n <= i0_n;
    if i1_v = '1' then
      if i1_m = '0' then
        su(signed(x_rd), resize(signed(x_rd), 18), '0', '0', "000001", '0', C_RAW, D_NONE, (others => '0'));
        if i1_n = 0 then su_f <= '1'; end if; if i1_n = 255 then su_l <= '1'; end if;
      else su(signed(x_rd), rsv, '1', '1', nsh, '1', C_S12, D_H, "00" & i1_n); end if;
    end if;

    ------------------------------------------------------------ sorties du matvec
    yv1 <= yv; yr1 <= yr;
    if yv = '1' then
      yr <= yr + 1; x_ra <= yr(7 downto 0);
      x32 := rnd; x32 := x32 xor shift_left(x32, 13); x32 := x32 xor shift_right(x32, 17); x32 := x32 xor shift_left(x32, 5);
      if mv_dst = D_CLS then rnd <= x32; gu_a <= rnd(31 downto 22); end if;
      if mv_dst = D_XADD then su(sat25(yd), pm, '1', '1', ps, '1', C_RAW, mv_dst, yr);
      elsif mv_dst = D_V then su(sat25(yd), pm, '1', '1', ps, '1', C_S8, mv_dst, yr);
      elsif mv_dst = D_T then su(sat25(yd), pm, '1', '1', ps, '1', C_S16, mv_dst, yr);
      elsif mv_dst = D_U then su(sat25(yd), pm, '1', '1', ps, '1', C_U12, mv_dst, yr); end if;
      cn <= "001";
    elsif cn /= 0 then                                           -- bruit de Gumbel, une fois la table lue
      cn <= cn + 1;
      if cn = 4 and mv_dst = D_CLS then su(gu_q, pm, '1', '1', ps, '1', C_RAW, D_CLS, yr - 1); end if;
    end if;

    ------------------------------------------------------------ resultats de l'unite scalaire
    if r_v = '1' then
      if r_t(13 downto 10) /= D_NONE then dbg_we <= '1'; end if; dbg_sel <= r_t(13 downto 10); dbg_addr <= unsigned(r_t(9 downto 0)); dbg_data <= resize(r, 32);
      case r_t(13 downto 10) is
        when D_X => x_we <= '1'; x_wa <= unsigned(r_t(7 downto 0)); x_wd <= std_logic_vector(r(15 downto 0));
        when D_XADD =>
          xs := resize(r, 26) + resize(signed(x_rd), 26); if xs > 32767 then xs := to_signed(32767, 26); elsif xs < -32768 then xs := to_signed(-32768, 26); end if;
          x_we <= '1'; x_wa <= unsigned(r_t(7 downto 0)); x_wd <= std_logic_vector(xs(15 downto 0)); dbg_data <= resize(xs, 32);
        when D_H => h_we <= '1'; h_wa <= unsigned(r_t(9 downto 0)); h_wd <= std_logic_vector(r(11 downto 0));
        when D_T => t_we <= '1'; t_wa <= unsigned(r_t(8 downto 0)); t_wd <= std_logic_vector(r(15 downto 0));
        when D_QM => qm_wl(to_integer(unsigned(r_t(2 downto 0)))) <= '1'; qm_wa <= unsigned(r_t(8 downto 3)); qm_wd <= std_logic_vector(r(7 downto 0));
        when D_V => vpack <= std_logic_vector(r(7 downto 0)) & vpack(63 downto 8);
          if r_t(2 downto 0) = "111" then vw_we <= '1'; kv_wa <= slot & unsigned(r_t(5 downto 3)); kv_wd <= std_logic_vector(r(7 downto 0)) & vpack(63 downto 8); end if;
        when D_U => su(r, r(17 downto 0), '1', '1', to_unsigned(16, 6), '1', C_U8, D_H, unsigned(r_t(9 downto 0)) + 256);
        when D_CLS =>
          z := shift_right(yd, 2); if greedy = '0' then z := z + resize(r, 32); end if; dbg_data <= z;
          if unsigned(r_t(8 downto 0)) = 0 or z > best then best <= z; best_i <= unsigned(r_t(8 downto 0)); end if;
        when others => null;
      end case;
    end if;

    ------------------------------------------------------------ copie de k vers le cache
    copy_v1 <= copy_v; copy_w1 <= copy_w;
    if copy_v1 = '1' then kw_we <= '1'; kv_wa <= slot & copy_w1; for l in 0 to 7 loop kv_wd(8*l+7 downto 8*l) <= qm_q(l); end loop; end if;

    ------------------------------------------------------------ lanes d'attention
    la(1) <= la(0); la(2) <= la(1); for i in 3 to 8 loop la(i) <= la(i-1); end loop;
    bq := bank_q(2 * layer + 1) when kv_isv = '1' else bank_q(2 * layer);
    for l in 0 to 7 loop
      ln_a(l) <= signed(bq(8*l+7 downto 8*l));
      ln_b(l) <= resize(signed(std_logic_vector'('0' & em_q)), 18) when kv_isv = '1' else resize(signed(qm_q(l)), 18);
    end loop;
    for i in 0 to 3 loop t1(i) <= acc(2*i)(21 downto 0) + acc(2*i+1)(21 downto 0); end loop;   -- acc valides avec la(5)
    for i in 0 to 1 loop t2(i) <= t1(2*i) + t1(2*i+1); end loop;
    t3 <= t2(0) + t2(1);
    if la(8).v = '1' and la(8).l = '1' then
      sm_we <= '1'; sm_wa <= sj; sm_wd <= std_logic_vector(t3); sj <= sj + 1; if t3 > smax then smax <= t3; end if;
    end if;
    -- softmax : score -> unite scalaire -> table exp2
    b1_v <= b0_v; b1_j <= b0_j;
    if b1_v = '1' then su(resize(smax, 25) - resize(signed(sm_q), 25), pm, '1', '1', ps, '0', C_RAW, D_SOFT, "000" & b1_j); end if;
    e1_v <= '0';
    if r_v = '1' and r_t(13 downto 10) = D_SOFT then
      e1_v <= '1'; e1_j <= unsigned(r_t(6 downto 0)); re_a <= "10" & unsigned(r(7 downto 0)); e1_s <= unsigned(r(11 downto 8)); e1_z <= '0' when r < 4096 else '1';
    end if;
    e2_v <= e1_v; e2_j <= e1_j; e2_s <= e1_s; e2_z <= e1_z;
    if e2_v = '1' then
      ev := shift_right(unsigned(re_q(15 downto 0)), to_integer(e2_s)); if e2_z = '1' then ev := (others => '0'); end if;
      em_we <= '1'; em_wa <= e2_j; em_wd <= std_logic_vector(ev); esum <= esum + ev;
    end if;
  end if; end process;
end architecture;
