-- Agent + coprocesseur avec un faux coeur : <READ><SW><n3> puis texte, puis <ON><LED><n5>. Verifie les tokens recus par le coeur et la LED.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use std.env.all;
entity tb_agent is end entity;
architecture a of tb_agent is
  signal clk, pv, pc, pl, pr, cc, cg, cs, cv, gv, ov, og, oi, od, anv, anr, av, son, ab : std_logic := '0'; signal cr : std_logic := '1'; signal pt, ct, gt, ot, ant : unsigned(8 downto 0) := (others => '0'); signal led, seg, sw : std_logic_vector(15 downto 0) := x"8008";
  type iv is array (natural range <>) of integer;
  constant P : iv := (0, 1, 300, 2, 0, 1, 301, 2, 0, 1, 302, 2, 0, 1, 303, 2);                                   -- quatre prompts
  constant REP : iv := (3, 44, 19, 200, 0, 32, 42, 21, 201, 0, 3, 45, 202, 0, 57, 25, 3, 50);                    -- ce que le coeur choisit ; le dernier attend 9 s : interrompu
  constant FED : iv := (0, 1, 300, 2, 3, 44, 19, 17, 4, 200, 0, 1, 301, 2, 32, 42, 21, 201, 0, 1, 302, 2, 3, 45, 19, 31, 4, 202, 0, 1, 303, 2, 57, 25, 3, 50);
begin clk <= not clk after 5 ns;
  u : entity work.agent port map (clk => clk, a_tok => ant, a_v => anv, a_rdy => anr, p_tok => pt, p_valid => pv, p_clear => pc, p_last => pl, p_auto => '1', p_greedy => '0', p_smart => '1', abort => ab, p_ready => pr,
    c_clear => cc, c_greedy => cg, c_sample => cs, c_valid => cv, c_tok => ct, c_ready => cr, g_tok => gt, g_valid => gv, o_tok => ot, o_valid => ov, o_gen => og, o_ins => oi, o_done => od);
  av <= ov and og and not oi;
  k : entity work.coproc port map (clk => clk, tok => ot, tok_v => av, abort => ab, poll => '0', tick => '0', mix => x"0000", sw => sw, btn => "00000", led => led, seg => seg, seg_on => son, g_cls => open, g_v => open, g_cmd => open, g_rdy => '1', a_tok => ant, a_v => anv, a_rdy => anr, tasks => open, busy => open);
  process variable i, j : natural := 0; begin                      -- faux coeur
    wait until rising_edge(clk) and cv = '1'; assert to_integer(ct) = FED(i) report "token " & integer'image(i) & " : " & integer'image(to_integer(ct)) & " attendu " & integer'image(FED(i)) severity failure; i := i + 1;
    cr <= '0'; wait for 300 ns; wait until rising_edge(clk);
    if cs = '1' then gt <= to_unsigned(REP(j), 9); gv <= '1'; j := j + 1; wait until rising_edge(clk); gv <= '0'; end if; wait until rising_edge(clk); cr <= '1';
  end process;
  process begin
    for q in 0 to 3 loop
      for i in 0 to 3 loop wait until falling_edge(clk) and pr = '1'; pt <= to_unsigned(P(4 * q + i), 9); pc <= '1' when q = 0 and i = 0 else '0'; pl <= '1' when i = 3 else '0'; pv <= '1'; wait until falling_edge(clk); pv <= '0'; end loop;
      if q = 3 then wait for 20 us; ab <= '1'; wait until falling_edge(clk); ab <= '0'; end if;
      wait until rising_edge(clk) and od = '1' for 50 us; assert od = '1' report "BLOQUE, prompt " & integer'image(q) severity failure;
    end loop;
    wait for 2 us; assert led = x"0020" report "LED" severity failure; report "agent OK"; finish;
  end process;
end architecture;
