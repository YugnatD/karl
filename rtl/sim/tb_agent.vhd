-- Faux coeur : renvoie 39 (<SW_READ>), 200, 0 ; verifie la suite exacte de tokens recue par le coeur.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use std.env.all;
entity tb_agent is end entity;
architecture a of tb_agent is
  signal clk, pv, pc, pl, pr, cc, cg, cs, cv, gv, ov, og : std_logic := '0'; signal cr : std_logic := '1'; signal pt, ct, gt, ot : unsigned(8 downto 0) := (others => '0');
  type iv is array (natural range <>) of integer; constant EXP : iv := (0, 1, 300, 2, 39, 7, 12, 22, 40, 200); constant OUTP : iv := (39, 7, 12, 22, 40, 200, 0); constant REP : iv := (39, 200, 0);
begin clk <= not clk after 5 ns;
  u : entity work.agent port map (clk, x"8021", pt, pv, pc, pl, '1', '1', '0', '0', pr, cc, cg, cs, cv, ct, cr, gt, gv, ot, ov, og, open);
  process variable k, r : natural := 0; variable s : std_logic; begin
    wait until rising_edge(clk) and cv = '1' and cr = '1'; s := cs;
    assert to_integer(ct) = EXP(k) report "recu " & integer'image(to_integer(ct)) severity failure; assert s = '1' or (k /= 3 and k < 8) report "sample" severity failure; assert s = '0' or k = 3 or k >= 8 report "sample en trop" severity failure;
    k := k + 1; cr <= '0'; wait for 100 ns; wait until rising_edge(clk); if s = '1' then gt <= to_unsigned(REP(r), 9); gv <= '1'; r := r + 1; end if; cr <= '1'; wait until rising_edge(clk); gv <= '0';
  end process;
  process variable k : natural := 0; begin
    wait until rising_edge(clk) and ov = '1' and og = '1'; assert to_integer(ot) = OUTP(k) report "sortie " & integer'image(to_integer(ot)) severity failure; k := k + 1;
    if k = OUTP'length then report "agent OK"; finish; end if;
  end process;
  process begin for i in 0 to 3 loop wait until falling_edge(clk) and pr = '1'; pt <= to_unsigned(EXP(i), 9); pc <= '1' when i = 0 else '0'; pl <= '1' when i = 3 else '0'; pv <= '1'; wait until falling_edge(clk); pv <= '0'; end loop; wait for 100 us; report "BLOQUE" severity failure; end process;
end architecture;
