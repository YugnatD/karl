-- Karl par UART, en IDs de tokens bruts (avant le tokenizer materiel).
-- PC -> carte, 2 octets par token : 1er = 1 sample greedy 0000 id8... : bit7=1, bit6=sample, bit5=greedy, bit4=clear, bits1..0 = id(8..7) ; 2e : bit7=0, id(6..0).
-- carte -> PC : meme format pour le token choisi ; un token sans sample renvoie aussi un accuse 0x80 0x7F avec bit6=0.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity coretest is
  port (clk : in std_logic; uart_rx : in std_logic; uart_tx : out std_logic; led : out std_logic_vector(15 downto 0);
        qspi_cs_n : out std_logic; qspi_dq : inout std_logic_vector(3 downto 0));
end entity;
architecture rtl of coretest is
  signal rx, txd, sd : std_logic_vector(7 downto 0) := (others => '0'); signal rx_v, txv, txr, sv, sr, fs, fp : std_logic := '0'; signal fa : unsigned(23 downto 0);
  signal hi : std_logic_vector(7 downto 0) := (others => '0');
  signal tok, ot, lat : unsigned(8 downto 0) := (others => '0'); signal smp, grd, tv, tr, ov, clr, got, busy : std_logic := '0'; signal snd : natural range 0 to 2 := 0;
  signal t : unsigned(31 downto 0) := (others => '0');
begin
  u_rx : entity work.uart_rx port map (clk => clk, rx => uart_rx, data => rx, valid => rx_v);
  u_tx : entity work.uart_tx port map (clk => clk, data => txd, valid => txv, ready => txr, tx => uart_tx);
  u_q : entity work.qspi_stream port map (clk => clk, phase => "011", start => fs, stop => fp, addr => fa, m_data => sd, m_valid => sv, m_ready => sr, cs_n => qspi_cs_n, dq => qspi_dq);
  u_c : entity work.karl_core port map (clk => clk, clear => clr, greedy => grd, tok => tok, tok_sample => smp, tok_valid => tv, tok_ready => tr, out_tok => ot, out_valid => ov,
    fl_start => fs, fl_stop => fp, fl_addr => fa, s_data => sd, s_valid => sv, s_ready => sr, dbg_we => open, dbg_sel => open, dbg_addr => open, dbg_data => open);
  led <= busy & "000000" & std_logic_vector(lat);
  process (clk) begin if rising_edge(clk) then
    txv <= '0'; clr <= '0';
    if rx_v = '1' then
      if rx(7) = '1' then hi <= rx; if rx(4) = '1' then clr <= '1'; end if;
      else tok <= unsigned(hi(1 downto 0) & rx(6 downto 0)); smp <= hi(6); grd <= hi(5); tv <= '1'; end if;
    end if;
    if tv = '1' and tr = '1' then tv <= '0'; busy <= '1'; got <= '0';
    elsif busy = '1' then
      if ov = '1' then lat <= ot; got <= '1'; end if;
      if tr = '1' then busy <= '0'; snd <= 1; end if;
    end if;
    if snd /= 0 and txr = '1' and txv = '0' then
      txv <= '1';
      if snd = 1 then txd <= '1' & got & "0000" & std_logic_vector(lat(8 downto 7)); snd <= 2; else txd <= '0' & std_logic_vector(lat(6 downto 0)); snd <= 0; end if;
    end if;
  end if; end process;
end architecture;
