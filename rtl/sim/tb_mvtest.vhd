library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use std.env.all; use std.textio.all;
entity tb_mvtest is end entity;
architecture a of tb_mvtest is
  signal clk : std_logic := '0'; signal tx, cs : std_logic; signal dq : std_logic_vector(3 downto 0); signal led : std_logic_vector(15 downto 0);
begin
  clk <= not clk after 5 ns; dq <= "HHHH";
  u : entity work.mvtest generic map (ADDR0 => 0, BAUD_DIV => 4) port map (clk, tx, led, cs, dq);
  f : entity work.flash_model generic map (FILENAME => "flash.bin", SIZE => 262144) port map (cs, dq);
  process variable l : line; variable c : std_logic_vector(7 downto 0); variable k : natural := 0; begin
    wait until falling_edge(tx); wait for 60 ns;
    for j in 0 to 7 loop c(j) := tx; wait for 40 ns; end loop;
    if c = x"0A" then writeline(output, l); k := k + 1; if k = 2 then finish; end if;
    else write(l, character'val(to_integer(unsigned(c)))); end if;
  end process;
end architecture;
