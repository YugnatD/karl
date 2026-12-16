library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use std.env.all; use std.textio.all;
entity tb_terminal is end entity;
architecture a of tb_terminal is
  signal clk, vwe, rv, tv, pv, pc, pl, gv, gd, ab, ac : std_logic := '0'; signal vd, rx, tx : std_logic_vector(7 downto 0) := (others => '0'); signal pt, gt : unsigned(8 downto 0) := (others => '0');
  type txt_t is array (0 to 4095) of integer; signal o : txt_t; signal on_i : natural := 0; signal mark : natural := 0;
begin clk <= not clk after 5 ns;
  u : entity work.terminal port map (clk, vwe, vd, rx, rv, tx, tv, '1', pt, pv, pc, pl, '1', gt, gv, gd, ab, ac);
  process (clk) begin if rising_edge(clk) and tv = '1' then o(on_i mod 4096) <= to_integer(unsigned(tx)); on_i <= on_i + 1; end if; end process;
  process
    file fv : text open read_mode is "voc.txt"; file ft : text open read_mode is "term.txt"; file fg : text open read_mode is "gen.txt"; file fe : text open read_mode is "gen_exp.txt";
    variable l, lg, le : line; variable n, v, m, g, tot : integer := 0; type ia is array (0 to 63) of integer; variable gs, es : ia; variable ng, ne, base : integer;
  begin
    while not endfile(fv) loop readline(fv, l); read(l, v); wait until falling_edge(clk); vwe <= '1'; vd <= std_logic_vector(to_unsigned(v, 8)); end loop; wait until falling_edge(clk); vwe <= '0'; wait for 1 us;
    readline(fg, lg); read(lg, ng); for i in 0 to ng - 1 loop read(lg, v); gs(i) := v; end loop; readline(fe, le); read(le, ne); for i in 0 to ne - 1 loop read(le, v); es(i) := v; end loop;
    while not endfile(ft) loop
      readline(ft, l); read(l, n); for i in 1 to n loop read(l, v); wait until falling_edge(clk); rx <= std_logic_vector(to_unsigned(v, 8)); rv <= '1'; wait until falling_edge(clk); rv <= '0'; wait for 300 ns; end loop;
      wait until falling_edge(clk); rx <= x"0D"; rv <= '1'; wait until falling_edge(clk); rv <= '0';
      readline(ft, l); read(l, n);
      for i in 1 to n loop
        read(l, v); wait until rising_edge(clk) and pv = '1' for 20 us; assert pv = '1' report "pas de token, ligne " & integer'image(m) severity failure;
        assert to_integer(pt) = v report "ligne " & integer'image(m) & " token " & integer'image(i) & " : " & integer'image(to_integer(pt)) & " attendu " & integer'image(v) severity failure;
        assert (pl = '1') = (i = n) and (pc = '1') = (i = 1 and m = 0) report "drapeaux" severity failure; tot := tot + 1; wait until falling_edge(clk);
      end loop;
      wait for 1 us; base := on_i;
      for i in 0 to ng - 1 loop wait until falling_edge(clk); gt <= to_unsigned(gs(i), 9); gv <= '1'; if i = ng - 1 then gd <= '1'; end if; wait until falling_edge(clk); gv <= '0'; gd <= '0'; wait for 500 ns; end loop; wait for 1 us;
      assert on_i - base = ne report "longueur du texte " & integer'image(on_i - base) & "/" & integer'image(ne) severity failure;
      for i in 0 to ne - 1 loop assert o((base + i) mod 4096) = es(i) report "texte " & integer'image(i) severity failure; end loop; m := m + 1;
    end loop;
    report "terminal OK : " & integer'image(m) & " lignes, " & integer'image(tot) & " tokens"; finish;
  end process;
end architecture;
