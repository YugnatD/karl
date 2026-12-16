-- Coprocesseur contre le simulateur Python (donnees : rtl/sim/gen_coproc.py).
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use std.textio.all; use std.env.all;
entity tb_coproc is end entity;
architecture sim of tb_coproc is
  signal clk, tv, poll, tick, son, gcl, gv, gr, av, ar, busy : std_logic := '0'; signal tok, at : unsigned(8 downto 0) := (others => '0'); signal sw, led, seg : std_logic_vector(15 downto 0) := (others => '0'); signal btn : std_logic_vector(4 downto 0) := "00000";
  signal gc : std_logic_vector(23 downto 0); signal run : std_logic_vector(3 downto 0);
  type log_t is array (0 to 8191) of natural; signal gl, al : log_t := (others => 0); signal gn, an : natural := 0; signal clr : std_logic := '0'; signal cnt : unsigned(3 downto 0) := x"0";
begin
  clk <= not clk after 5 ns; gr <= cnt(1) and gv; ar <= cnt(2);
  dut : entity work.coproc port map (clk => clk, tok => tok, tok_v => tv, abort => '0', poll => poll, tick => tick, mix => x"0000", sw => sw, btn => btn, led => led, seg => seg, seg_on => son,
    g_cls => gcl, g_v => gv, g_cmd => gc, g_rdy => gr, a_tok => at, a_v => av, a_rdy => ar, tasks => run, busy => busy);
  process (clk) begin if rising_edge(clk) then
    cnt <= cnt + 1;
    if clr = '1' then gn <= 0; an <= 0; end if;
    if gv = '1' and gr = '1' then
      for j in 0 to 5 loop gl(gn + j) <= to_integer(unsigned(gc(23 - 4 * j downto 20 - 4 * j))); end loop;
      gl(gn) <= to_integer(unsigned(gc(22 downto 20))); gl(gn + 5) <= to_integer(unsigned(gc(2 downto 0))); if gcl = '1' then gl(gn) <= 8; end if; gn <= gn + 6;
    end if;
    if av = '1' and ar = '1' then al(an) <= to_integer(at); an <= an + 1; end if;
  end if; end process;
  process
    file f : text open read_mode is "coproc.txt"; variable ln : line; variable k, n, v, e1, e2, e3, e4 : integer; variable step, err, to_cnt : natural := 0;
  begin
    for j in 1 to 5 loop wait until rising_edge(clk); end loop;
    loop
      readline(f, ln); read(ln, k); exit when k = 0; step := step + 1; clr <= '1'; wait until rising_edge(clk); clr <= '0';
      if k = 1 then
        read(ln, n);
        for j in 1 to n loop read(ln, v); tok <= to_unsigned(v, 9); tv <= '1'; wait until rising_edge(clk); tv <= '0'; wait until rising_edge(clk); end loop;
        tok <= to_unsigned(100, 9); tv <= '1'; wait until rising_edge(clk); tv <= '0';
      else read(ln, v); sw <= std_logic_vector(to_unsigned(v, 16)); read(ln, v); btn <= std_logic_vector(to_unsigned(v, 5)); poll <= '1'; tick <= '1'; wait until rising_edge(clk); poll <= '0'; tick <= '0'; end if;
      to_cnt := 0; wait until rising_edge(clk); wait until rising_edge(clk);
      while busy = '1' loop wait until rising_edge(clk); to_cnt := to_cnt + 1; assert to_cnt < 2000000 report "bloque a l'etape " & integer'image(step) severity failure; end loop;
      wait until rising_edge(clk);
      readline(f, ln); read(ln, e1); read(ln, e2); read(ln, e3); read(ln, e4);
      if to_integer(unsigned(led)) /= e1 or to_integer(unsigned(seg)) /= e2 or (son = '1') /= (e3 = 1) or to_integer(unsigned(run)) /= e4 then
        report "etape " & integer'image(step) & " : led " & integer'image(to_integer(unsigned(led))) & "/" & integer'image(e1) & " seg " & integer'image(to_integer(unsigned(seg))) & "/" & integer'image(e2) & " taches " & integer'image(to_integer(unsigned(run))) & "/" & integer'image(e4); err := err + 1; end if;
      readline(f, ln); read(ln, n); if n /= gn then report "etape " & integer'image(step) & " : GPU " & integer'image(gn) & "/" & integer'image(n); err := err + 1; else for j in 0 to n - 1 loop read(ln, v); if v /= gl(j) then report "etape " & integer'image(step) & " : GPU mot " & integer'image(j); err := err + 1; end if; end loop; end if;
      readline(f, ln); read(ln, n); if n /= an then report "etape " & integer'image(step) & " : reponse " & integer'image(an) & "/" & integer'image(n); err := err + 1; else for j in 0 to n - 1 loop read(ln, v); if v /= al(j) then report "etape " & integer'image(step) & " : reponse mot " & integer'image(j); err := err + 1; end if; end loop; end if;
      assert err < 4 report "trop d'ecarts" severity failure;
    end loop;
    assert err = 0 report "ecarts" severity failure; report "coproc OK : " & integer'image(step) & " etapes"; stop;
  end process;
end architecture;
