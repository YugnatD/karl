-- Karl complet : coeur + terminal (texte <-> tokens) + agent (generation autonome, interrupteurs) + actions (LED, VGA, 7 segments, timer).
-- UART 115200 8N1 : terminal texte au demarrage. FF B1 passe en mode binaire (tests), FE en sort.
-- Mode binaire, en IDs de tokens, 2 octets : 1 S G C Q A id8 id7 | 0 id6..id0
--   S : dernier token du prompt (choisir le suivant)   G : greedy   C : oublier le contexte avant
--   A : avec S, generer jusqu'a <end> ; sans S, executer l'id directement comme une action (test)
--   Q (1er octet seul) : etat sur 9 octets : LED(2) chiffres(2) allumes&show&forme couleur interrupteurs(2) timer(periode, 0 = arrete)
-- carte -> PC : 1 gen 0000 id8 id7 | 0 id6..id0 ; gen = 0 : simple accuse d'un token de prompt.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity karl_top is
  port (clk : in std_logic; uart_rx : in std_logic; uart_tx : out std_logic; led : out std_logic_vector(15 downto 0); sw : in std_logic_vector(15 downto 0);
        vga_r, vga_g, vga_b : out std_logic_vector(3 downto 0); vga_hs, vga_vs : out std_logic;
        seg : out std_logic_vector(6 downto 0); an : out std_logic_vector(3 downto 0);
        qspi_cs_n : out std_logic; qspi_dq : inout std_logic_vector(3 downto 0));
end entity;
architecture rtl of karl_top is
  signal rx, txd, sd : std_logic_vector(7 downto 0) := (others => '0'); signal rx_v, txv, txr, sv, sr, fs, fp : std_logic := '0'; signal fa : unsigned(23 downto 0);
  signal hi : std_logic_vector(7 downto 0) := (others => '0');
  signal pt, ct, gt, ot, lat, at : unsigned(8 downto 0) := (others => '0'); signal pv, pr, cc, cg, cs, cv, cr, gv, ov, og, got, ex, av : std_logic := '0';
  signal snd : natural range 0 to 2 := 0; signal sta : std_logic_vector(71 downto 0) := (others => '0'); signal sn : natural range 0 to 9 := 0;
  signal leds, digits, sws, swm : std_logic_vector(15 downto 0) := (others => '0'); signal dig_on : std_logic_vector(3 downto 0); signal show, ton : std_logic; signal shape : unsigned(2 downto 0);
  signal aau, agr, asm, bin, breq, pff, act, tpv, tpc, tpl, ttv, trv, tgv, od, ab, vwe, apv, apc, apl, uv, ttr : std_logic := '0'; signal tpt, apt : unsigned(8 downto 0); signal ttx, vd, trx, ud : std_logic_vector(7 downto 0); signal seed : unsigned(15 downto 0) := (others => '0');
  signal color : std_logic_vector(2 downto 0); signal per, perv : unsigned(7 downto 0);
begin
  u_rx : entity work.uart_rx port map (clk => clk, rx => uart_rx, data => rx, valid => rx_v);
  u_tx : entity work.uart_tx port map (clk => clk, data => ud, valid => uv, ready => txr, tx => uart_tx);
  u_q : entity work.qspi_stream port map (clk => clk, phase => "011", start => fs, stop => fp, addr => fa, m_data => sd, m_valid => sv, m_ready => sr, cs_n => qspi_cs_n, dq => qspi_dq);
  u_c : entity work.karl_core port map (clk => clk, clear => cc, greedy => cg, seed => seed, voc_we => vwe, voc_d => vd, tok => ct, tok_sample => cs, tok_valid => cv, tok_ready => cr, out_tok => gt, out_valid => gv,
    fl_start => fs, fl_stop => fp, fl_addr => fa, s_data => sd, s_valid => sv, s_ready => sr, dbg_we => open, dbg_sel => open, dbg_addr => open, dbg_data => open);
  u_g : entity work.agent port map (clk => clk, sw => sw, p_tok => apt, p_valid => apv, p_clear => apc, p_last => apl, p_auto => aau, p_greedy => agr, p_smart => asm, abort => ab, p_ready => pr,
    c_clear => cc, c_greedy => cg, c_sample => cs, c_valid => cv, c_tok => ct, c_ready => cr, g_tok => gt, g_valid => gv, o_tok => ot, o_valid => ov, o_gen => og, o_done => od);
  u_t : entity work.terminal port map (clk => clk, voc_we => vwe, voc_d => vd, rx => trx, rx_v => trv, tx => ttx, tx_v => ttv, tx_ready => ttr,
    p_tok => tpt, p_valid => tpv, p_clear => tpc, p_last => tpl, p_ready => pr, g_tok => ot, g_valid => tgv, g_done => od, abort => ab, active => act);
  apt <= pt when bin = '1' else tpt; apv <= pv when bin = '1' else tpv; apc <= hi(4) when bin = '1' else tpc; apl <= hi(6) when bin = '1' else tpl;
  aau <= hi(2) or not bin; agr <= hi(5) and bin; asm <= not bin; tgv <= ov and og and not bin;
  ud <= txd when bin = '1' else ttx; uv <= txv when bin = '1' else ttv; ttr <= txr and not bin;
  
  u_a : entity work.actions port map (clk => clk, tok => at, valid => av, led => leds, show => show, shape => shape, color => color, digits => digits, dig_on => dig_on, timer_on => ton, period => per);
  u_v : entity work.vga_shapes port map (clk => clk, show => show, shape => shape, color => color, r => vga_r, g => vga_g, b => vga_b, hs => vga_hs, vs => vga_vs);
  u_s : entity work.seg7 port map (clk => clk, digits => digits, dig_on => dig_on, seg => seg, an => an);
  led <= leds; perv <= per when ton = '1' else (others => '0');
  process (clk) begin if rising_edge(clk) then
    txv <= '0'; ex <= '0'; av <= '0'; swm <= sw; sws <= swm; seed <= seed + 1;
    trv <= (rx_v and not rx(7) and not bin) or (breq and act); trx <= rx; if breq = '1' then trx <= x"03"; end if;   -- demande du mode binaire pendant une reponse : on l'interrompt
    if rx_v = '1' then pff <= '0'; if rx = x"FF" then pff <= '1'; end if; end if;
    if bin = '0' then
      if rx_v = '1' and rx = x"B1" and pff = '1' then breq <= '1'; end if;
      if breq = '1' and act = '0' then bin <= '1'; breq <= '0'; snd <= 0; end if;
    elsif rx_v = '1' and rx = x"FE" then bin <= '0';
    elsif rx_v = '1' then
      if rx(7) = '1' then hi <= rx;
        if rx(3) = '1' then sta <= leds & digits & dig_on & show & std_logic_vector(shape) & "00000" & color & sws & std_logic_vector(perv); sn <= 9; end if;
      else
        pt <= unsigned(hi(1 downto 0) & rx(6 downto 0)); if hi(2) = '1' and hi(6) = '0' then ex <= '1'; else pv <= '1'; end if;
      end if;
    end if;
    if pv = '1' and pr = '1' then pv <= '0'; end if;
    if ov = '1' then lat <= ot; got <= og; if bin = '1' then snd <= 1; end if; at <= ot; av <= og; elsif ex = '1' then at <= pt; av <= '1'; end if;
    if sn /= 0 then
      if txr = '1' and txv = '0' then txv <= '1'; txd <= sta(71 downto 64); sta <= sta(63 downto 0) & x"00"; sn <= sn - 1; end if;
    elsif snd /= 0 and ov = '0' and txr = '1' and txv = '0' then
      txv <= '1';
      if snd = 1 then txd <= '1' & got & "0000" & std_logic_vector(lat(8 downto 7)); snd <= 2; else txd <= '0' & std_logic_vector(lat(6 downto 0)); snd <= 0; end if;
    end if;
  end if; end process;
end architecture;
